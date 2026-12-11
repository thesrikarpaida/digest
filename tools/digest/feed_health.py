#!/usr/bin/env python3
"""
feed_health.py: list (and optionally prune) feeds that have stopped working.

Every real run of build_digest.py records each feed's fetch result in
state/feed-health.json. A feed counts as dead when it has failed every run for
at least DIGEST_DEAD_FEED_RUNS runs in a row (default 4) AND it is at least
DIGEST_DEAD_FEED_DAYS days (default 30) since it last worked, or since it was
first tracked if it never worked. With a weekly schedule that is about a month
of misses, so a site that is down for a day or two is never flagged.

Run:  python feed_health.py            list dead feeds and which list holds them
      python feed_health.py --failing  also list feeds failing now, not dead yet
      python feed_health.py --prune    comment dead feeds out of their lists
                                       (the line stays, prefixed with why, so
                                       it is easy to restore; pinned feeds are
                                       never pruned, only reported)
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEALTH_FILE = HERE / "state" / "feed-health.json"
LIST_FILES = sorted((HERE / "categorized").glob("*.txt")) or [HERE / "feeds.txt"]


def cfg(name, default):
    if os.environ.get(name):
        return os.environ[name]
    env = HERE / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, _, val = line.partition("=")
            if key.strip() == name and val.strip():
                return val.strip().strip('"').strip("'")
    return default


def where(url):
    """List files (and line numbers) that hold an active entry for url."""
    hits = []
    for f in LIST_FILES:
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not line.lstrip().startswith("#") and line.split("#")[0].strip() == url:
                hits.append((f, i))
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--failing", action="store_true",
                    help="also show feeds that are failing but not dead yet")
    ap.add_argument("--prune", action="store_true",
                    help="comment dead feeds out of their list files")
    args = ap.parse_args()

    if not HEALTH_FILE.exists():
        raise SystemExit("No state/feed-health.json yet: it is written by the "
                         "first real (non --dry-run) run of build_digest.py.")
    health = json.loads(HEALTH_FILE.read_text(encoding="utf-8"))
    now = dt.datetime.now(dt.timezone.utc)
    min_runs = int(cfg("DIGEST_DEAD_FEED_RUNS", "4"))
    min_days = int(cfg("DIGEST_DEAD_FEED_DAYS", "30"))

    dead, failing = [], []
    for url, h in health.items():
        if not h.get("fails"):
            continue
        since = h.get("last_ok") or h.get("first_seen")
        days = (now - dt.datetime.fromisoformat(since)).days if since else 0
        row = (url, days, h)
        (dead if h["fails"] >= min_runs and days >= min_days else failing).append(row)
    dead.sort(key=lambda r: -r[1])
    failing.sort(key=lambda r: -r[2]["fails"])

    ok = sum(1 for h in health.values() if not h.get("fails"))
    print(f"{len(health)} feeds tracked: {ok} working, {len(failing)} failing, "
          f"{len(dead)} dead (failing {min_runs}+ runs and {min_days}+ days).")

    def show(rows, title):
        if not rows:
            return
        print(f"\n{title}")
        for url, days, h in rows:
            files = ", ".join(f"{f.name}:{n}" for f, n in where(url)) or "not in any list"
            worked = (f"last worked {h['last_ok'][:10]}" if h.get("last_ok")
                      else "never worked")
            print(f"  {url}\n      {h['fails']} failed runs, {worked}, {files}\n"
                  f"      {h.get('last_error', '')}")

    show(dead, "DEAD")
    if args.failing:
        show(failing, "FAILING (not dead yet)")

    if args.prune and dead:
        today = now.strftime("%Y-%m-%d")
        pruned = 0
        for url, _, h in dead:
            for f, n in where(url):
                lines = f.read_text(encoding="utf-8").split("\n")
                if "# pin" in lines[n - 1]:
                    print(f"\nSkipped pinned feed {url}: check it by hand.")
                    continue
                reason = (h.get("last_error") or "failing").replace("\n", " ")[:80]
                lines[n - 1] = f"# dead {today} ({reason}): {lines[n - 1].strip()}"
                f.write_text("\n".join(lines), encoding="utf-8")
                pruned += 1
        print(f"\nCommented out {pruned} line(s). Review with `git diff "
              "tools/digest/categorized`; delete the `# dead ...:` prefix to restore one.")
    elif args.prune:
        print("\nNothing to prune.")


if __name__ == "__main__":
    main()
