#!/usr/bin/env python3
"""
build_digest.py — build the security + AI digest for the Chirpy site.

It turns a large set of RSS/Atom feeds into a small, curated, de-duplicated set
of posts, summarized by an LLM. It runs three STREAMS, each with its own feed
lists in categorized/, its own prompt and its own section on the site:

  news    news.txt + other.txt   -> home feed, DEEP DIVES, TOP PICKS
  skills  skill-building.txt     -> SKILL BUILDING (topic tags + level)
  people  people.txt             -> PEOPLE (individual bloggers; `# pin` feeds
                                    are always included)

DIGEST_STREAMS picks which run (default: all three). If categorized/ is
missing, it falls back to a single news stream over feeds.txt.

Flow (per stream):
  1. Read the stream's feed URLs. feeds-core.txt is a smaller trusted subset
     used only by the OpenRouter fallback for news.
  2. Fetch every feed concurrently (with per-host throttling so high-volume
     hosts like medium.com don't rate-limit us). Keep only entries inside the
     lookback window that aren't already in state/seen.json, newest first,
     capped to DIGEST_MAX_CANDIDATES.
  3. Curate with an LLM — Google Gemini by default (thinking disabled for
     speed), OpenRouter as an automatic fallback. The model selects the items
     that matter, rewrites each headline, writes a 3-6 sentence summary, and
     assigns severity, tags, a section ("feed" or "deep-dives"), and a
     must_know flag.
  4. Enforce the rules in CODE, not on trust: de-duplicate near-identical
     stories (shared CVE id or high title overlap), cap output to
     DIGEST_MAX_PUBLISH, and cap must_know ("Top Picks") per stream (news 5,
     skills 1, people 1 by default).
  5. Write each item into its own Jekyll collection at _digest/<run-date>/<slug>.md
     (a separate collection so the digest never shows up on the personal blog).
  6. Record every candidate considered in seen.json so it's never reprocessed.
     If every provider fails, publish NOTHING and leave the items unseen so the
     next run retries them (no half-baked junk on the live site) — unless
     DIGEST_ALLOW_RAW_FALLBACK=true, which permits un-curated link posts.

Config is via environment variables / a local .env file; see .env.example and
README.md for every knob. API keys are sent as request headers (never in a URL)
and scrubbed from all console/log output.

Run:  python build_digest.py            (writes posts)
      python build_digest.py --dry-run  (reports only; writes nothing)
      python build_digest.py --verbose  (also lists every unreachable feed)
"""

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse, urljoin

import feedparser
import requests
from dateutil import parser as dateparser

# ----------------------------------------------------------------------------
# Paths & config
# ----------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent          # .../blog
# Digest items go in their own collection (NOT _posts), so they don't show on
# the home/BLOG page. Each run writes to a dated subfolder under here.
DIGEST_DIR = REPO_ROOT / "_digest"
FEEDS_FILE = HERE / "feeds.txt"            # legacy single list (see STREAMS)
CORE_FEEDS_FILE = HERE / "feeds-core.txt"   # small, trusted subset for fallback
FEEDS_DIR = HERE / "categorized"           # one or more feed lists per stream
STATE_DIR = HERE / "state"
SEEN_FILE = STATE_DIR / "seen.json"
HEALTH_FILE = STATE_DIR / "feed-health.json"  # per-feed fetch history (see feed_health.py)
RUN_LOG = STATE_DIR / "run.log"

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Some feeds stamp dates with non-standard zone abbreviations; map them so
# dateutil doesn't warn/fail (UT and GMT are effectively UTC).
TZINFOS = {"UT": dt.timezone.utc, "GMT": dt.timezone.utc, "UTC": dt.timezone.utc}

# Feed fetching: per-feed (connect, read) timeout so a slow/dead feed can't
# stall the whole run, and a UA since some feeds reject the default.
FETCH_TIMEOUT = (10, 20)
USER_AGENT = ("Mozilla/5.0 (compatible; rm-fr-digest/1.0; "
              "+https://rm-fr.dev/blog/)")

# Set by main(): when False, per-feed fetch failures are summarized, not listed.
VERBOSE = False


class _Tee:
    """Write to several streams at once (console + log file)."""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            try:
                s.write(data)
                s.flush()
            except (ValueError, OSError):
                pass

    def flush(self):
        for s in self.streams:
            try:
                s.flush()
            except (ValueError, OSError):
                pass

# Maps the human-facing section name the model returns to the `section`
# front-matter slug used by the tab pages (Feed / Deep Dives).
SECTION_SLUGS = {"feed": "feed", "deep dives": "deep-dives"}
DEFAULT_SECTION = "feed"
VALID_SEVERITY = {"low", "medium", "high", "critical"}


def load_dotenv():
    """Minimal .env loader (only sets vars that aren't already in the env)."""
    env_path = HERE / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def cfg(name, default=None):
    # Treat an unset OR empty-string value (e.g. a GitHub Actions variable that
    # isn't set) as "use the default".
    val = os.environ.get(name)
    return val if val not in (None, "") else default


def _scrub(text):
    """Strip API keys from a string before it is logged."""
    text = str(text)
    for var in ("GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        val = os.environ.get(var)
        if val:
            text = text.replace(val, "***REDACTED***")
    # Also redact any leftover `?key=` / `&key=` query params just in case.
    text = re.sub(r"([?&]key=)[^\s&]+", r"\1***REDACTED***", text)
    return text


# ----------------------------------------------------------------------------
# Feed fetching
# ----------------------------------------------------------------------------
def read_feeds(path=FEEDS_FILE, pinned=None):
    """Read feed URLs from a list file.

    One URL per line; `#` starts a comment, including after a URL. A trailing
    `# pin` marks the feed as pinned: its posts are always published by the
    stream (used for people you follow closely). Pinned URLs are added to the
    `pinned` set when one is passed in.
    """
    urls = []
    if not Path(path).exists():
        return urls
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        url, _, comment = line.partition("#")
        url = url.strip()
        if not url:
            continue
        urls.append(url)
        if pinned is not None and comment.strip().lower().startswith("pin"):
            pinned.add(url)
    return urls


def entry_id(entry):
    raw = entry.get("id") or entry.get("link") or entry.get("title", "")
    return hashlib.sha1(raw.strip().lower().encode("utf-8")).hexdigest()


def entry_datetime(entry):
    for key in ("published", "updated", "created"):
        val = entry.get(key)
        if val:
            try:
                d = dateparser.parse(val, tzinfos=TZINFOS)
                if d.tzinfo is None:
                    d = d.replace(tzinfo=dt.timezone.utc)
                return d.astimezone(dt.timezone.utc)
            except (ValueError, OverflowError, TypeError):
                pass
    return None


def clean_text(html, limit=600):
    text = re.sub(r"<[^>]+>", " ", html or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


_HOST_GUARD = threading.Lock()
_host_mutex = {}     # host -> Lock (serialize requests to the same host)
_host_last = {}      # host -> last request time (space them out)


def _host_lock(host):
    with _HOST_GUARD:
        return _host_mutex.setdefault(host, threading.Lock())


def _fetch_feed(url):
    """Fetch + parse one feed. Returns (url, parsed|Exception).

    Requests to the same host are serialized and spaced by DIGEST_HOST_GAP
    seconds so that hosts carrying many feeds (e.g. medium.com) don't see a
    burst and rate-limit us. A single retry covers transient 429/503/network
    blips.
    """
    host = urlparse(url).netloc.lower()
    gap = float(cfg("DIGEST_HOST_GAP", "0.8"))
    lock = _host_lock(host)
    err = None
    for attempt in range(2):
        resp = None
        with lock:
            wait = gap - (time.monotonic() - _host_last.get(host, 0.0))
            if wait > 0:
                time.sleep(wait)
            try:
                resp = requests.get(url, timeout=FETCH_TIMEOUT,
                                    headers={"User-Agent": USER_AGENT})
            except Exception as exc:  # noqa: BLE001
                err = exc
            finally:
                _host_last[host] = time.monotonic()
        if resp is None:
            if attempt == 0:
                time.sleep(2)
                continue
            return url, err
        if resp.status_code in (429, 503) and attempt == 0:
            time.sleep(5)
            continue
        try:
            resp.raise_for_status()
            return url, feedparser.parse(resp.content)
        except Exception as exc:  # noqa: BLE001
            return url, exc
    return url, (err or RuntimeError("retry exhausted"))


# url -> None (fetched and parsed as a feed) or an error string, for this run.
FEED_RESULTS = {}


def _feed_error(parsed):
    """Return why a 200 response is not a usable feed, or None if it is."""
    if parsed.entries or parsed.feed.get("title"):
        return None
    exc = getattr(parsed, "bozo_exception", None)
    return f"not a feed ({type(exc).__name__ if exc else 'no entries or title'})"


def collect_candidates(feeds, seen, lookback_hours, max_candidates, core_urls=None,
                       pinned_urls=None):
    core_urls = core_urls or set()
    pinned_urls = pinned_urls or set()
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=lookback_hours)
    workers = max(1, int(cfg("DIGEST_FETCH_WORKERS", "24")))

    # Fetch all feeds concurrently — this is the slow part otherwise.
    print(f"  fetching concurrently ({workers} workers)...")
    results, failures = [], 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for url, parsed in ex.map(_fetch_feed, feeds):
            problem = (_scrub(parsed) if isinstance(parsed, Exception)
                       else _feed_error(parsed))
            FEED_RESULTS[url] = problem[:200] if problem else None
            if problem:
                failures += 1
                if VERBOSE:
                    print(f"  ! skip {url}: {problem}", file=sys.stderr)
            else:
                results.append((url, parsed))
    if failures:
        print(f"  ({failures} feed(s) unreachable, skipped"
              f"{'' if VERBOSE else '; run with --verbose to list them'})")

    candidates = []
    for url, parsed in results:
        source = parsed.feed.get("title", url)
        base = urljoin(url, parsed.feed.get("link", ""))
        is_core = url in core_urls
        is_pinned = url in pinned_urls
        for entry in parsed.entries:
            eid = entry_id(entry)
            if eid in seen:
                continue
            when = entry_datetime(entry)
            if when is None or when < cutoff:
                continue
            candidates.append({
                "id": eid,
                "title": entry.get("title", "").strip(),
                "link": urljoin(base, entry.get("link", "").strip()),
                "source": source,
                "published": when.isoformat(),
                "summary": clean_text(entry.get("summary", "")),
                "core": is_core,
                "pinned": is_pinned,
            })
    # newest first, then cap -- but pinned feeds never fall off the end.
    candidates.sort(key=lambda c: c["published"], reverse=True)
    pinned = [c for c in candidates if c["pinned"]]
    rest = [c for c in candidates if not c["pinned"]]
    return pinned + rest[:max(0, max_candidates - len(pinned))]


# ----------------------------------------------------------------------------
# LLM curation
# ----------------------------------------------------------------------------
# Topic tags, shared by every stream. A fixed vocabulary (instead of
# free-form tags) keeps the Tags page useful: the same subject always lands
# under the same tag, across News, Skill Building and People. Edit freely;
# anything the model returns outside this list is dropped. tools/digest/
# retag.py maps older free-form tags onto this list.
TOPIC_TAGS = [
    # what happened (mostly News)
    "vulnerability", "zero-day", "malware", "ransomware", "data-breach",
    "threat-intel", "phishing", "cybercrime", "policy",
    # where / what it touches
    "ai-security", "llm", "agents", "web", "api", "cloud", "aws", "identity",
    "active-directory", "windows", "linux", "macos", "mobile", "network",
    "supply-chain", "ics-ot", "hardware", "kernel", "crypto", "privacy",
    # practice areas
    "red-team", "pentest", "appsec", "detection", "dfir",
    "reverse-engineering", "binary-exploitation", "fuzzing", "tooling",
    "ctf", "homelab", "career", "product",
]
VALID_LEVELS = {"beginner", "intermediate", "advanced"}

# What the reader (me) is building skills in. Steers SKILL BUILDING selection.
# Override with DIGEST_INTERESTS in .env / repo variables.
DEFAULT_INTERESTS = (
    "AI and LLM security (prompt injection, agent and tool abuse, red-teaming "
    "models, guardrails); offensive security (pentesting, red team, C2, "
    "Active Directory); binary exploitation and reverse engineering; DFIR and "
    "detection engineering (Windows event logs, Sigma, ATT&CK); cloud "
    "security (AWS); ICS/OT security; hardware hacking; Linux internals; "
    "homelab and self-hosting."
)

NEWS_SYSTEM = (
    "You are the editor of a security + AI intelligence digest. You receive a "
    "list of candidate news items pulled from RSS feeds. Select only the items "
    "that genuinely matter to a security engineer or offensive-security "
    "practitioner: new CVEs and exploits, breaches, malware/threat-actor "
    "activity, notable tooling/research, and major AI developments with security "
    "relevance. Aggressively drop marketing, low-value, or off-topic items. "
    "CRITICAL — DE-DUPLICATE: many feeds carry the SAME underlying story. If two "
    "or more candidates describe the same event, vulnerability, breach, or "
    "report, output it only ONCE, choosing the single most authoritative/complete "
    "source and discarding the rest. Never emit two items about the same story. "
    "For each selected item, rewrite the headline cleanly and write a concise "
    "3-6 sentence summary in your own words."
)
CURATE_SYSTEM = NEWS_SYSTEM   # backward-compatible name

SKILLS_SYSTEM = (
    "You curate the SKILL BUILDING section of a security practitioner's "
    "digest. Candidates come from company, lab and research-team blogs. Pick "
    "posts that teach something a practitioner can learn from and reproduce: "
    "technique write-ups, exploit and vulnerability deep dives, tool "
    "walkthroughs, detection/DFIR methods, research with method shown. Drop "
    "product announcements, marketing, hiring, event recaps, funding news, and "
    "pure news with no method. Prefer topics matching the reader's interests, "
    "but keep an exceptional post on another topic. Never emit two posts on "
    "the same subject."
)

PEOPLE_SYSTEM = (
    "You curate the PEOPLE section of a security digest: posts from blogs "
    "written by individual people. The point is to follow people, so filter "
    "lightly. Keep every real post (technical write-ups, essays, project logs, "
    "career or building-in-public posts). Drop only non-posts: link dumps with "
    "no commentary, 'blog moved' or placeholder notices, sponsor posts, and "
    "near-empty entries. Keep the author's own title (fix only whitespace or "
    "encoding), and summarize in your own words."
)


def _listing(candidates, show_pinned=False):
    rows = []
    for i, c in enumerate(candidates):
        pin = "  [PINNED]" if show_pinned and c.get("pinned") else ""
        rows.append(
            f"[{i}]{pin} TITLE: {c['title']}\n"
            f"    SOURCE: {c['source']}\n"
            f"    SNIPPET: {c['summary']}\n"
            f"    URL: {c['link']}"
        )
    return "\n\n".join(rows)


def curate_prompt(candidates, max_publish):
    """NEWS stream prompt (the original digest)."""
    return (
        f"Here are {len(candidates)} candidate items. First merge duplicates "
        f"(the same story from different outlets is ONE item), then select the "
        f"most important. HARD LIMIT: return NO MORE THAN {max_publish} objects "
        f"total — never exceed {max_publish}.\n\n"
        f"{_listing(candidates)}\n\n"
        "Return ONLY a JSON array (no prose, no code fences). Each element:\n"
        "{\n"
        '  "index": <int, the [n] of the source item>,\n'
        '  "title": "<rewritten clean headline>",\n'
        '  "summary": "<3-6 sentence summary in your own words>",\n'
        '  "section": "Feed" | "Deep Dives",  '
        "// Deep Dives only for deep technical analysis/long reads\n"
        '  "severity": "low" | "medium" | "high" | "critical",\n'
        f'  "tags": [1-3 tags, ONLY from this list: {", ".join(TOPIC_TAGS)}],\n'
        '  "must_know": true | false  // true for AT MOST 3-5 of the single most '
        "critical items in the whole batch; default false. Most items are false.\n"
        "}\n"
        "If nothing is worth publishing, return []."
    )


def skills_prompt(candidates, max_publish):
    interests = cfg("DIGEST_INTERESTS", DEFAULT_INTERESTS)
    return (
        f"Reader's interests: {interests}\n\n"
        f"Here are {len(candidates)} candidate posts. Select the best ones for "
        f"building skills. HARD LIMIT: return NO MORE THAN {max_publish} "
        f"objects.\n\n"
        f"{_listing(candidates)}\n\n"
        "Return ONLY a JSON array (no prose, no code fences). Each element:\n"
        "{\n"
        '  "index": <int, the [n] of the source item>,\n'
        '  "title": "<clean title; keep the original wording where it is clear>",\n'
        '  "summary": "<2-4 sentences: what the post teaches and what you '
        'would come away able to do>",\n'
        f'  "tags": [1-3 tags, ONLY from this list: {", ".join(TOPIC_TAGS)}],\n'
        '  "level": "beginner" | "intermediate" | "advanced",\n'
        '  "must_know": true | false  // true for AT MOST ONE post: the single '
        "standout read of the batch, only if one clearly stands out; default false\n"
        "}\n"
        "If nothing qualifies, return []."
    )


def people_prompt(candidates, max_publish):
    return (
        f"Here are {len(candidates)} candidate posts from personal blogs. "
        f"Items marked [PINNED] come from people the reader follows closely: "
        f"ALWAYS include every [PINNED] item. HARD LIMIT: return NO MORE THAN "
        f"{max_publish} objects; if you must cut, cut the least substantial "
        f"non-pinned posts.\n\n"
        f"{_listing(candidates, show_pinned=True)}\n\n"
        "Return ONLY a JSON array (no prose, no code fences). Each element:\n"
        "{\n"
        '  "index": <int, the [n] of the source item>,\n'
        '  "title": "<the author\'s title>",\n'
        '  "summary": "<1-3 sentences in your own words: what the post is about>",\n'
        f'  "tags": [1-3 tags, ONLY from this list: {", ".join(TOPIC_TAGS)}],\n'
        '  "must_know": true | false  // true for AT MOST ONE post: the single '
        "standout read of the batch, only if one clearly stands out; default false\n"
        "}\n"
        "If nothing qualifies, return []."
    )


# Each stream reads its own feed lists, has its own prompt and limits, and
# publishes into its own `section` (which is what the tab pages filter on).
# `files` are relative to categorized/. The publish/candidate caps are read
# from the named env vars, falling back to the defaults shown.
STREAMS = {
    "news": {
        "files": ["news.txt", "other.txt"],
        "system": NEWS_SYSTEM,
        "prompt": curate_prompt,
        "max_publish": ("DIGEST_MAX_PUBLISH", "20"),
        "max_candidates": ("DIGEST_MAX_CANDIDATES", "120"),
        "max_must_know": ("DIGEST_MAX_MUST_KNOW", "5"),
    },
    "skills": {
        "files": ["skill-building.txt"],
        "system": SKILLS_SYSTEM,
        "prompt": skills_prompt,
        "max_publish": ("DIGEST_SKILLS_MAX_PUBLISH", "12"),
        "max_candidates": ("DIGEST_SKILLS_MAX_CANDIDATES", "100"),
        "max_must_know": ("DIGEST_SKILLS_MAX_MUST_KNOW", "1"),
    },
    "people": {
        "files": ["people.txt"],
        "system": PEOPLE_SYSTEM,
        "prompt": people_prompt,
        "max_publish": ("DIGEST_PEOPLE_MAX_PUBLISH", "25"),
        "max_candidates": ("DIGEST_PEOPLE_MAX_CANDIDATES", "120"),
        "max_must_know": ("DIGEST_PEOPLE_MAX_MUST_KNOW", "1"),
    },
}


def extract_json_array(text):
    """Pull the first JSON array out of a model response, tolerating fences/prose."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            pass
    return None


def call_openrouter(system, prompt):
    api_key = cfg("OPENROUTER_API_KEY")
    if not api_key:
        return None
    model = cfg("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if cfg("OPENROUTER_SITE_URL"):
        headers["HTTP-Referer"] = cfg("OPENROUTER_SITE_URL")
    if cfg("OPENROUTER_APP_NAME"):
        headers["X-Title"] = cfg("OPENROUTER_APP_NAME")
    payload = {
        "model": model,
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    }
    last_err = None
    for attempt in range(3):
        try:
            resp = requests.post(OPENROUTER_URL, headers=headers,
                                 json=payload, timeout=120)
            if resp.status_code in (429, 500, 502, 503, 504):
                wait = 8 * (attempt + 1)
                print(f"  openrouter busy ({resp.status_code}), "
                      f"retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = extract_json_array(content)
            if parsed is None:
                last_err = "could not parse JSON from model output"
                print(f"  ! {last_err}; retrying...", file=sys.stderr)
                continue
            return parsed
        except (requests.RequestException, KeyError, ValueError) as exc:
            last_err = _scrub(exc)
            print(f"  ! OpenRouter error: {last_err}", file=sys.stderr)
            time.sleep(4 * (attempt + 1))
    print(f"  ! giving up on LLM curation: {last_err}", file=sys.stderr)
    return None


def call_gemini(system, prompt):
    """Curate via Google Gemini (free tier through Google AI Studio)."""
    api_key = cfg("GEMINI_API_KEY")
    if not api_key:
        return None
    model = cfg("GEMINI_MODEL", "gemini-2.5-flash")
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model}:generateContent")
    # Key goes in a header (never the URL) so it can't leak into logs/errors.
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    gen_config = {
        "temperature": 0.3,
        "responseMimeType": "application/json",
        # Max length of the model's reply (not a billing/quota limit; free
        # models stay free). Big enough that the JSON never truncates.
        "maxOutputTokens": int(cfg("GEMINI_MAX_OUTPUT_TOKENS", "16384")),
    }
    # 2.5 models "think" by default, which is slow and unnecessary for curation
    # and is the usual cause of read timeouts on the free tier. Turn it off.
    if "2.5" in model:
        gen_config["thinkingConfig"] = {"thinkingBudget": 0}
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [
            {"role": "user", "parts": [{"text": prompt}]},
        ],
        "generationConfig": gen_config,
    }
    last_err = None
    for attempt in range(4):
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=180)
            # 429 = rate limit; 5xx = transient overload -> back off and retry.
            if resp.status_code in (429, 500, 502, 503, 504):
                wait = 8 * (attempt + 1)
                print(f"  gemini busy ({resp.status_code}), retrying in {wait}s...",
                      file=sys.stderr)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = extract_json_array(content)
            if parsed is None:
                last_err = "could not parse JSON from Gemini output"
                print(f"  ! {last_err}; retrying...", file=sys.stderr)
                continue
            return parsed
        except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
            last_err = _scrub(exc)
            print(f"  ! Gemini error: {last_err}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    print(f"  ! giving up on Gemini: {last_err}", file=sys.stderr)
    return None


def _provider_candidates(name, candidates, stream="news"):
    """Pick the candidate slice a provider should curate over.

    OpenRouter's free models have a small context window and tight rate
    limits, so for NEWS it only sees the trusted 'core' feeds
    (feeds-core.txt); every stream is capped to OPENROUTER_MAX_CANDIDATES.
    Pinned items are always kept. Gemini (large context) sees the full list.
    """
    if name == "openrouter":
        pinned = [c for c in candidates if c.get("pinned")]
        rest = [c for c in candidates if not c.get("pinned")]
        if stream == "news":
            rest = [c for c in rest if c.get("core")] or rest
        cap = int(cfg("OPENROUTER_MAX_CANDIDATES", "40"))
        return pinned + rest[:max(0, cap - len(pinned))]
    return candidates


def call_llm(candidates, max_publish, stream="news"):
    """Try the primary provider, then the other as a fallback.

    Returns a list of normalized, ready-to-write items, or None if every
    provider with a key failed (so the caller can avoid publishing junk and
    can retry the same items next run).
    """
    spec = STREAMS[stream]
    providers = {"gemini": call_gemini, "openrouter": call_openrouter}
    keyed = {
        "gemini": bool(cfg("GEMINI_API_KEY")),
        "openrouter": bool(cfg("OPENROUTER_API_KEY")),
    }
    if not any(keyed.values()):
        print("  no LLM key found in environment "
              "(checked GEMINI_API_KEY, OPENROUTER_API_KEY)", file=sys.stderr)
        return None
    print(f"  providers with keys: "
          f"{', '.join(n for n, ok in keyed.items() if ok)}")
    primary = cfg("LLM_PRIMARY", "gemini").strip().lower()
    if primary not in providers:
        primary = "gemini"
    order = [primary] + [p for p in providers if p != primary]
    for name in order:
        if not keyed[name]:
            continue
        subset = _provider_candidates(name, candidates, stream)
        print(f"  trying {name} over {len(subset)} candidate(s)...")
        raw = providers[name](spec["system"], spec["prompt"](subset, max_publish))
        if raw is not None:
            items = normalize_selection(raw, subset, stream)
            print(f"  curated via {name}: {len(items)} item(s)")
            return items
    return None


def _topic_tags(raw_tags):
    allowed = set(TOPIC_TAGS)
    tags = []
    for t in raw_tags or []:
        t = slugify(t)
        if t in allowed and t not in tags:
            tags.append(t)
    return tags[:3]


def normalize_selection(selection, candidates, stream="news"):
    """Validate model output and merge it back with source metadata."""
    out, used = [], set()
    for item in selection:
        if not isinstance(item, dict):
            continue
        try:
            idx = int(item["index"])
        except (KeyError, ValueError, TypeError):
            continue
        if idx < 0 or idx >= len(candidates) or idx in used:
            continue
        used.add(idx)
        src = candidates[idx]
        base = {
            "title": item.get("title") or src["title"],
            "summary": item.get("summary") or src["summary"],
            "source": src["source"],
            "link": src["link"],
            "published": src["published"],
            "must_know": False,
            "pinned": bool(src.get("pinned")),
        }
        if stream == "news":
            section = SECTION_SLUGS.get(
                str(item.get("section", "")).strip().lower(), DEFAULT_SECTION)
            severity = str(item.get("severity", "medium")).lower()
            if severity not in VALID_SEVERITY:
                severity = "medium"
            base.update({
                "section": section,
                "severity": severity,
                "tags": _topic_tags(item.get("tags")),
                "must_know": bool(item.get("must_know", False)),
            })
        elif stream == "skills":
            level = str(item.get("level", "")).strip().lower()
            base.update({
                "section": "skills",
                "tags": _topic_tags(item.get("tags")) or ["tooling"],
                "level": level if level in VALID_LEVELS else "intermediate",
                "must_know": bool(item.get("must_know", False)),
            })
        else:  # people
            base.update({
                "section": "people",
                "tags": _topic_tags(item.get("tags")),
                "author": src["source"],
                "must_know": bool(item.get("must_know", False)),
            })
        out.append(base)

    # Safety net: pinned feeds are always published, even if the model dropped
    # them. They go in with the feed's own snippet as the summary.
    if stream == "people":
        for idx, src in enumerate(candidates):
            if src.get("pinned") and idx not in used:
                out.append({
                    "title": src["title"],
                    "summary": src["summary"] or "(no summary provided by source)",
                    "source": src["source"],
                    "link": src["link"],
                    "published": src["published"],
                    "must_know": False,
                    "section": "people",
                    "tags": [],
                    "author": src["source"],
                    "pinned": True,
                })
    return out


# Generic words that shouldn't drive similarity (every security headline has them).
_DEDUPE_STOP = {
    "the", "a", "an", "to", "of", "in", "for", "and", "on", "with", "via", "is",
    "are", "as", "at", "by", "from", "into", "could", "have", "has", "new",
    "attack", "attacks", "flaw", "flaws", "vulnerability", "vulnerabilities",
    "bug", "bugs", "exploit", "exploited", "allows", "allow", "lets", "let",
    "used", "critical", "released", "update", "updated", "warns", "warning",
}
_CVE_RE = re.compile(r"cve-\d{4}-\d{4,7}", re.IGNORECASE)


def _title_tokens(title):
    toks = set(re.findall(r"[a-z0-9]+", (title or "").lower()))
    return {t for t in toks if t not in _DEDUPE_STOP and len(t) > 1}


def _cve_ids(item):
    text = f"{item.get('title', '')} {item.get('summary', '')}".lower()
    return set(_CVE_RE.findall(text))


def _dedupe_items(items, threshold=0.45):
    """Drop near-duplicate stories. A safety net over the model's own de-dup:
    many feeds carry the same story and the model sometimes emits 2-3 variants.

    Two signals: a shared CVE id (strong), or high title-token overlap (Jaccard).
    """
    kept, kept_tokens, kept_cves = [], [], []
    for it in items:
        toks = _title_tokens(it.get("title", ""))
        cves = _cve_ids(it)
        dup = (cves and any(cves & kc for kc in kept_cves)) or (
            toks and any(
                kt and len(toks & kt) / len(toks | kt) >= threshold
                for kt in kept_tokens
            )
        )
        if dup:
            continue
        kept.append(it)
        kept_tokens.append(toks)
        kept_cves.append(cves)
    return kept


_SEV_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _cap_must_know(items, cap):
    """Keep must_know on only the top `cap` items (by severity); demote the rest.

    Top Picks should be the few highest-impact stories, not most of the feed.
    """
    flagged = [it for it in items if it.get("must_know")]
    if len(flagged) <= cap:
        return items
    flagged.sort(key=lambda it: _SEV_RANK.get(it.get("severity", "low"), 9))
    keep = {id(it) for it in flagged[:cap]}
    for it in items:
        if it.get("must_know") and id(it) not in keep:
            it["must_know"] = False
    return items


def raw_fallback(candidates, max_publish, stream="news"):
    """No-LLM mode: publish newest items as plain link posts."""
    section = {"news": DEFAULT_SECTION}.get(stream, stream)
    out = []
    for c in candidates[:max_publish]:
        item = {
            "title": c["title"],
            "summary": c["summary"] or "(no summary provided by source)",
            "section": section,
            "tags": [],
            "must_know": False,
            "source": c["source"],
            "link": c["link"],
            "published": c["published"],
        }
        if stream == "news":
            item["severity"] = "medium"
        if stream == "people":
            item["author"] = c["source"]
        out.append(item)
    return out


# ----------------------------------------------------------------------------
# Post writing
# ----------------------------------------------------------------------------
def slugify(text):
    text = re.sub(r"[^\w\s-]", "", (text or "").lower())
    text = re.sub(r"[\s_-]+", "-", text).strip("-")
    return text[:70] or "item"


SEVERITY_PROMPT = {
    "critical": "prompt-danger",
    "high": "prompt-warning",
    "medium": "prompt-info",
    "low": "prompt-tip",
}


def yaml_escape(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def _label(item):
    bits = [item["section"]]
    for key in ("severity", "level"):
        if item.get(key):
            bits.append(item[key])
    if item.get("must_know"):
        bits.append("MUST-KNOW")
    return " / ".join(bits)


def write_post(item, out_dir, dry_run=False):
    published = dateparser.parse(item["published"]).astimezone(dt.timezone.utc)
    fm_date = published.strftime("%Y-%m-%d %H:%M:%S +0000")
    slug = slugify(item["title"])
    path = out_dir / f"{slug}.md"
    n = 2
    while path.exists():
        path = out_dir / f"{slug}-{n}.md"
        n += 1

    tags = ", ".join(item.get("tags") or [])
    fm = [
        "---",
        f"title: {yaml_escape(item['title'])}",
        f"date: {fm_date}",
        f"section: {item['section']}",
        f"tags: [{tags}]",
    ]
    # Optional, per-stream fields: severity (news), level (skills),
    # author (people). The layouts render whichever are present.
    if item.get("severity"):
        fm.append(f"severity: {item['severity']}")
    if item.get("level"):
        fm.append(f"level: {item['level']}")
    if item.get("author"):
        fm.append(f"author: {yaml_escape(item['author'])}")
    fm += [
        f"must_know: {'true' if item.get('must_know') else 'false'}",
        "sources:",
        f"  - title: {yaml_escape(item['source'])}",
        f"    url: {yaml_escape(item['link'])}",
        "---",
        "",
    ]
    # Body is just the summary; the digest layout renders the severity pill,
    # date, tags, and sources from front matter.
    content = "\n".join(fm) + item["summary"] + "\n"

    if dry_run:
        print(f"  [dry-run] would write {path.name}  "
              f"({_label(item)})")
        return None
    out_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"  + {path.name}  ({_label(item)})")
    return path


# ----------------------------------------------------------------------------
# State
# ----------------------------------------------------------------------------
def load_seen():
    if not SEEN_FILE.exists():
        return {}
    try:
        return json.loads(SEEN_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def save_seen(seen):
    # Prune entries older than 60 days to keep the file small.
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=60)).isoformat()
    pruned = {k: v for k, v in seen.items() if v >= cutoff}
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    SEEN_FILE.write_text(json.dumps(pruned, indent=0, sort_keys=True),
                         encoding="utf-8")


def _dead_feeds(health, now=None):
    """Feeds that have failed every run for a while: at least
    DIGEST_DEAD_FEED_RUNS runs in a row AND DIGEST_DEAD_FEED_DAYS days since
    they last worked (or since they were first tracked, if they never did)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    min_runs = int(cfg("DIGEST_DEAD_FEED_RUNS", "4"))
    min_days = int(cfg("DIGEST_DEAD_FEED_DAYS", "30"))
    dead = []
    for url, h in health.items():
        since = h.get("last_ok") or h.get("first_seen")
        if not since or h.get("fails", 0) < min_runs:
            continue
        days = (now - dt.datetime.fromisoformat(since)).days
        if days >= min_days:
            dead.append((url, days, h))
    return sorted(dead, key=lambda x: -x[1])


def update_feed_health(all_feeds, now_iso):
    """Fold this run's FEED_RESULTS into state/feed-health.json."""
    try:
        health = json.loads(HEALTH_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        health = {}
    for url, err in FEED_RESULTS.items():
        h = health.setdefault(url, {"first_seen": now_iso, "fails": 0})
        if err is None:
            h.update({"last_ok": now_iso, "fails": 0})
            h.pop("last_error", None)
        else:
            h["fails"] = h.get("fails", 0) + 1
            h["last_error"] = err
            h["last_fail"] = now_iso
    # forget feeds that were removed from every list
    health = {u: h for u, h in health.items() if u in all_feeds}
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    HEALTH_FILE.write_text(json.dumps(health, indent=1, sort_keys=True),
                           encoding="utf-8")
    dead = _dead_feeds(health)
    if dead:
        print(f"\n{len(dead)} feed(s) look dead (failing every run for "
              f"{cfg('DIGEST_DEAD_FEED_DAYS', '30')}+ days). "
              "Run `python feed_health.py` to list them, or "
              "`python feed_health.py --prune` to comment them out.")


# ----------------------------------------------------------------------------
# Logging
# ----------------------------------------------------------------------------
def _start_logging(dry_run):
    """Tee stdout/stderr to state/run.log with a timestamped header."""
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        # Keep the log from growing without bound: trim to the recent ~500 KB.
        if RUN_LOG.exists() and RUN_LOG.stat().st_size > 1_000_000:
            tail = RUN_LOG.read_text(encoding="utf-8", errors="replace")[-500_000:]
            RUN_LOG.write_text(tail, encoding="utf-8")
        logf = open(RUN_LOG, "a", encoding="utf-8")
        logf.write(f"\n===== {dt.datetime.now(dt.timezone.utc).isoformat()} "
                   f"(dry_run={dry_run}) =====\n")
        sys.stdout = _Tee(sys.__stdout__, logf)
        sys.stderr = _Tee(sys.__stderr__, logf)
    except OSError as exc:
        print(f"  ! could not open run log: {exc}", file=sys.stderr)


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Build the security/AI digest.")
    ap.add_argument("--dry-run", action="store_true",
                    help="Don't write posts or update state; just report.")
    ap.add_argument("--verbose", action="store_true",
                    help="List every unreachable feed (otherwise just a count).")
    ap.add_argument("--rebuild", action="store_true",
                    help="Rebuild TODAY's digest from scratch: forget items already "
                         "seen today so the full recent pool is re-curated, and "
                         "replace today's folder. Use for a deliberate same-day "
                         "re-trigger; the normal weekly run does not need this.")
    args = ap.parse_args()

    load_dotenv()
    global VERBOSE
    VERBOSE = args.verbose or cfg("DIGEST_VERBOSE", "").strip().lower() \
        in ("1", "true", "yes")
    _start_logging(args.dry_run)

    # Weekly cadence: look back ~7.5 days so nothing slips between runs.
    lookback = int(cfg("DIGEST_LOOKBACK_HOURS", "180"))

    # Which streams to run. If categorized/ is missing, fall back to the old
    # behaviour: one NEWS stream over feeds.txt.
    legacy = not FEEDS_DIR.is_dir()
    wanted = [s.strip().lower() for s in
              cfg("DIGEST_STREAMS", "news,skills,people").split(",") if s.strip()]
    streams = ["news"] if legacy else [s for s in wanted if s in STREAMS]
    unknown = [s for s in wanted if s not in STREAMS]
    if unknown:
        print(f"  ! ignoring unknown stream(s) in DIGEST_STREAMS: {', '.join(unknown)}")

    core_urls = set(read_feeds(CORE_FEEDS_FILE))
    seen = load_seen()
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    run_dir = DIGEST_DIR / today

    # Same-day re-run = automatic rebuild.
    #
    # If today's folder already exists, a run has already happened today, so
    # this invocation is a re-trigger. In that case we forget every item marked
    # seen *today* so the full recent pool becomes eligible again, and the
    # replace-folder step below swaps in a complete fresh batch. On the normal
    # first run of a day the folder doesn't exist yet, so nothing is forgotten
    # and the run behaves exactly as before. (`--rebuild` forces this too, e.g.
    # for a local run before the folder exists.)
    rerun_today = run_dir.exists()
    if (rerun_today or args.rebuild) and not args.dry_run:
        before = len(seen)
        seen = {k: v for k, v in seen.items()
                if not str(v).startswith(today)}
        why = "today's folder already exists" if rerun_today else "--rebuild"
        print(f"Same-day rebuild ({why}): cleared {before - len(seen)} item(s) "
              "seen today so they are re-curated into a fresh batch.")

    allow_raw = cfg("DIGEST_ALLOW_RAW_FALLBACK", "false").strip().lower() \
        in ("1", "true", "yes")
    all_items, considered, failed = [], [], []
    # Every feed in every list (not just the streams run this time), so a
    # partial run never wipes the history of the others.
    all_feeds = set(read_feeds(FEEDS_FILE)) if legacy else {
        u for spec in STREAMS.values() for f in spec["files"]
        for u in read_feeds(FEEDS_DIR / f)}

    for name in streams:
        spec = STREAMS[name]
        pinned = set()
        if legacy:
            feeds = read_feeds(FEEDS_FILE, pinned)
        else:
            feeds = []
            for fname in spec["files"]:
                feeds += read_feeds(FEEDS_DIR / fname, pinned)
        feeds = list(dict.fromkeys(feeds))          # de-dupe, keep order
        max_candidates = int(cfg(*spec["max_candidates"]))
        max_publish = int(cfg(*spec["max_publish"]))

        print(f"\n== {name.upper()} == reading {len(feeds)} feeds "
              f"({len(pinned)} pinned; lookback {lookback}h)...")
        candidates = collect_candidates(feeds, seen, lookback, max_candidates,
                                        core_urls, pinned)
        print(f"Found {len(candidates)} new candidate items.")
        if not candidates:
            continue

        items = call_llm(candidates, max_publish, name)
        if items is None:
            if allow_raw:
                items = raw_fallback(candidates, max_publish, name)
                print(f"LLM unavailable — raw fallback selected {len(items)} item(s).")
            else:
                failed.append(name)
                print(f"LLM unavailable for {name}; publishing nothing from it "
                      "this run (no junk). Its items will be retried next run. "
                      "Set DIGEST_ALLOW_RAW_FALLBACK=true to override.")
                continue

        # Enforce de-duplication, the publish cap, and the Top Picks cap in
        # code — never trust the model to respect any of them on its own.
        # PEOPLE is not title-deduped: two people can write about the same
        # thing, and both posts belong in the section.
        n0 = len(items)
        if name != "people":
            items = _dedupe_items(items)
        keep = [it for it in items if it.get("pinned")]
        rest = [it for it in items if not it.get("pinned")]
        items = keep + rest[:max(0, max_publish - len(keep))]
        items = _cap_must_know(items, int(cfg(*spec["max_must_know"])))
        mk = sum(1 for it in items if it.get("must_know"))
        note = f" (trimmed from {n0} by dedupe/cap)" if len(items) != n0 else ""
        extra = f", {mk} flagged Top Pick"
        print(f"Publishing {len(items)} {name} item(s){extra}{note}.")

        all_items += items
        considered += candidates

    if not args.dry_run:
        update_feed_health(all_feeds, now_iso)

    if not all_items and not failed and not considered:
        print("Nothing new. Done.")
        return

    # Each run writes into its own dated subfolder (run_dir, set above).
    #
    # A re-run on the same UTC day REPLACES that day's folder rather than
    # appending to it — otherwise two runs in one day (e.g. a failed run that
    # still committed, then a manual re-trigger) stack up to 2x the posts in
    # one folder. We only wipe when we actually have fresh items to write and
    # this is a real run, so a no-result or failed-curation run never empties
    # an existing good folder.
    if all_items and not args.dry_run and run_dir.exists():
        shutil.rmtree(run_dir)
        print(f"Replacing existing {run_dir.name}/ with this run's items.")

    written = 0
    for item in all_items:
        if write_post(item, run_dir, dry_run=args.dry_run):
            written += 1

    if args.dry_run:
        print("[dry-run] state not modified.")
        return

    # Only advance state for streams whose curation actually ran. If every
    # provider failed for a stream, its candidates stay unseen so the next
    # run retries them.
    for c in considered:
        seen[c["id"]] = now_iso
    save_seen(seen)
    note = (f"; NOT advanced for {', '.join(failed)} (curation failed, "
            "retried next run)" if failed else "")
    print(f"Wrote {written} post(s); state updated ({len(seen)} ids tracked){note}.")


if __name__ == "__main__":
    main()
