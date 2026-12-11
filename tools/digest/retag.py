#!/usr/bin/env python3
"""
retag.py: map the free-form tags on older digest items onto TOPIC_TAGS.

Before Dec 2026 the News stream let the model invent its own tags, which left
~590 distinct tags (most used once). This rewrites only the `tags:` line of
each _digest/**/*.md so every item uses the shared vocabulary in
build_digest.py, keeping at most 3 tags in the order they first matched.
Items whose tags map to nothing keep an empty list.

Run:  python retag.py --dry-run   (report only)
      python retag.py             (rewrite files; review with git diff)
"""
import argparse
import ast
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIGEST_DIR = HERE.parent.parent / "_digest"


def _load_topic_tags():
    """Read TOPIC_TAGS straight out of build_digest.py (no imports needed)."""
    tree = ast.parse((HERE / "build_digest.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == "TOPIC_TAGS" for t in node.targets):
            return set(ast.literal_eval(node.value))
    raise SystemExit("TOPIC_TAGS not found in build_digest.py")


TOPIC = _load_topic_tags()

# Exact old tag -> new tag(s).
EXACT = {
    "rce": ["vulnerability"], "exploit": ["vulnerability"], "cve": ["vulnerability"],
    "exploitation": ["vulnerability"], "privilege-escalation": ["vulnerability"],
    "vulnerabilities": ["vulnerability"], "unauthenticated": ["vulnerability"],
    "code-execution": ["vulnerability"], "authentication-bypass": ["vulnerability"],
    "auth-bypass": ["vulnerability"], "sql-injection": ["vulnerability", "web"],
    "xss": ["vulnerability", "web"], "path-traversal": ["vulnerability"],
    "lpe": ["vulnerability"], "kev": ["vulnerability"], "patch": ["vulnerability"],
    "patch-tuesday": ["vulnerability", "windows"], "patch-now": ["vulnerability"],
    "poc": ["vulnerability"], "dos": ["vulnerability"],
    "sandbox-escape": ["vulnerability"], "vm-escape": ["vulnerability"],
    "container-escape": ["vulnerability", "cloud"],
    "vulnerability-research": ["vulnerability"], "exploit-development": ["binary-exploitation"],
    "kernel-exploit": ["kernel", "binary-exploitation"], "linux-kernel": ["kernel", "linux"],
    "ai": ["ai-security"], "openai": ["ai-security"], "anthropic": ["ai-security"],
    "prompt-injection": ["ai-security", "llm"], "ai-agents": ["agents", "ai-security"],
    "agentic-ai": ["agents", "ai-security"], "autonomous-agents": ["agents"],
    "ai-attacks": ["ai-security"], "ai-abuse": ["ai-security"], "litellm": ["llm"],
    "breach": ["data-breach"], "data-leak": ["data-breach"], "data-exposure": ["data-breach"],
    "customer-data": ["data-breach"], "data-exfiltration": ["data-breach"],
    "extortion": ["ransomware"], "cl0p": ["ransomware"], "shinyhunters": ["cybercrime"],
    "apt": ["threat-intel"], "threat-actor": ["threat-intel"], "espionage": ["threat-intel"],
    "cyber-espionage": ["threat-intel"], "nation-state": ["threat-intel"],
    "state-sponsored": ["threat-intel"], "china": ["threat-intel"], "russia": ["threat-intel"],
    "north-korea": ["threat-intel"], "threat-intelligence": ["threat-intel"],
    "infostealer": ["malware"], "botnet": ["malware"], "backdoor": ["malware"],
    "spyware": ["malware"], "rat": ["malware"], "rootkit": ["malware"],
    "web-shell": ["malware", "web"], "c2": ["red-team"], "cryptojacking": ["malware"],
    "npm": ["supply-chain"], "github-actions": ["supply-chain"], "cicd": ["supply-chain"],
    "third-party": ["supply-chain"], "developer-tools": ["supply-chain"],
    "github": ["supply-chain"], "gitlab": ["supply-chain"],
    "cloud-security": ["cloud"], "kubernetes": ["cloud"], "docker": ["cloud"],
    "azure": ["cloud"], "virtualization": ["cloud"], "vmware": ["cloud"], "vcenter": ["cloud"],
    "android": ["mobile"], "ios": ["mobile"], "mobile-security": ["mobile"],
    "google-pixel": ["mobile"], "frida": ["mobile", "reverse-engineering"],
    "critical-infrastructure": ["ics-ot"], "ics": ["ics-ot"], "ot": ["ics-ot"],
    "ot-security": ["ics-ot"], "plc": ["ics-ot"],
    "cryptocurrency": ["cybercrime"], "blockchain": ["cybercrime"], "fraud": ["cybercrime"],
    "identity-theft": ["cybercrime"], "hardware-wallet": ["hardware", "cybercrime"],
    "takedown": ["policy"], "arrest": ["policy"], "law-enforcement": ["policy"],
    "cisa": ["policy"], "fbi": ["policy"], "government": ["policy"],
    "social-engineering": ["phishing"], "vishing": ["phishing"], "aitm": ["phishing"],
    "credential-theft": ["identity"], "credentials": ["identity"], "oauth": ["identity"],
    "mfa-bypass": ["identity"], "authentication": ["identity"], "passwords": ["identity"],
    "account-takeover": ["identity"], "identity-management": ["identity"],
    "entra-id": ["identity"], "cookie-theft": ["identity"], "microsoft-365": ["identity"],
    "secrets-management": ["appsec"],
    "vpn": ["network"], "router": ["network"], "network-device": ["network"],
    "wi-fi": ["network"], "mikrotik": ["network"], "d-link": ["network"],
    "fortinet": ["network"], "fortigate": ["network"], "sonicwall": ["network"],
    "check-point": ["network"], "cisco": ["network"], "citrix": ["network"],
    "netscaler": ["network"], "f5": ["network"], "http2": ["network"], "http3": ["network"],
    "cdn": ["network"], "tor": ["privacy"], "signal": ["privacy"],
    "wordpress": ["web"], "drupal": ["web"], "magento": ["web"], "nextjs": ["web"],
    "web-vulnerability": ["web"], "web-security": ["web"], "web-application": ["web"],
    "browser-extension": ["web"], "browser-security": ["web"], "chrome": ["web"],
    "firefox": ["web"], "plugin-vulnerability": ["web"], "svg": ["web"],
    "ubuntu": ["linux"], "microsoft-defender": ["detection"], "endpoint-security": ["detection"],
    "edr-evasion": ["red-team"], "edr-bypass": ["red-team"], "evasion": ["red-team"],
    "persistence": ["red-team"], "post-exploitation": ["red-team"],
    "red-teaming": ["red-team"], "offensive-security": ["red-team"],
    "pentesting": ["pentest"], "incident-response": ["dfir"], "forensics": ["dfir"],
    "iot": ["hardware"], "iot-security": ["hardware"], "hardware-security": ["hardware"],
    "automotive": ["hardware"], "cryptography": ["crypto"], "encryption": ["crypto"],
    "security-tooling": ["tooling"], "open-source": ["tooling"], "automation": ["tooling"],
}
# Fallback substring rules for the long tail, checked in order.
RULES = [
    ("ransom", "ransomware"), ("phish", "phishing"), ("breach", "data-breach"),
    ("leak", "data-breach"), ("zero-day", "zero-day"), ("0day", "zero-day"),
    ("cve-", "vulnerability"), ("vuln", "vulnerability"), ("exploit", "vulnerability"),
    ("injection", "vulnerability"), ("bypass", "vulnerability"), ("rce", "vulnerability"),
    ("malware", "malware"), ("stealer", "malware"), ("trojan", "malware"),
    ("loader", "malware"), ("worm", "malware"), ("backdoor", "malware"),
    ("prompt", "ai-security"), ("llm", "llm"), ("agent", "agents"), ("ai-", "ai-security"),
    ("gpt", "ai-security"), ("claude", "ai-security"), ("gemini", "ai-security"),
    ("apt", "threat-intel"), ("espionage", "threat-intel"), ("threat", "threat-intel"),
    ("supply", "supply-chain"), ("pypi", "supply-chain"), ("package", "supply-chain"),
    ("cloud", "cloud"), ("aws", "aws"), ("azure", "cloud"), ("gcp", "cloud"),
    ("kubernetes", "cloud"), ("container", "cloud"),
    ("android", "mobile"), ("iphone", "mobile"), ("mobile", "mobile"),
    ("scada", "ics-ot"), ("ics", "ics-ot"), ("industrial", "ics-ot"), ("ot-", "ics-ot"),
    ("crypto", "cybercrime"), ("scam", "cybercrime"), ("fraud", "cybercrime"),
    ("sanction", "policy"), ("regulat", "policy"), ("law", "policy"), ("arrest", "policy"),
    ("credential", "identity"), ("password", "identity"), ("mfa", "identity"),
    ("sso", "identity"), ("okta", "identity"), ("active-directory", "active-directory"),
    ("kerberos", "active-directory"), ("router", "network"), ("firewall", "network"),
    ("dns", "network"), ("vpn", "network"), ("wordpress", "web"), ("browser", "web"),
    ("xss", "web"), ("csrf", "web"), ("kernel", "kernel"), ("firmware", "hardware"),
    ("iot", "hardware"), ("hardware", "hardware"), ("forensic", "dfir"),
    ("incident", "dfir"), ("edr", "detection"), ("siem", "detection"),
    ("detection", "detection"), ("reverse", "reverse-engineering"),
    ("fuzz", "fuzzing"), ("privacy", "privacy"), ("surveillance", "privacy"),
    ("red-team", "red-team"), ("c2", "red-team"), ("pentest", "pentest"),
    ("api", "api"), ("ctf", "ctf"),
]


def map_tag(tag):
    tag = tag.strip().strip('"').strip("'").lower()
    if tag in TOPIC:
        return [tag]
    if tag in EXACT:
        return EXACT[tag]
    for needle, new in RULES:
        if needle in tag:
            return [new]
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    files = sorted(DIGEST_DIR.glob("*/*.md"))
    changed, unmapped, result, empty = 0, Counter(), Counter(), 0
    for f in files:
        text = f.read_text(encoding="utf-8")
        m = re.search(r"^tags: \[(.*)\]$", text, re.M)
        if not m:
            continue
        old = [t.strip() for t in m.group(1).split(",") if t.strip()]
        new = []
        for t in old:
            mapped = map_tag(t)
            if not mapped:
                unmapped[t] += 1
            for n in mapped:
                if n in TOPIC and n not in new:
                    new.append(n)
        new = new[:3]
        if not new:
            empty += 1
        result.update(new)
        line = f"tags: [{', '.join(new)}]"
        if line != m.group(0):
            changed += 1
            if not args.dry_run:
                f.write_text(text[:m.start()] + line + text[m.end():], encoding="utf-8")
    print(f"{len(files)} items, {changed} retagged, {empty} left with no tag"
          f"{' (dry run)' if args.dry_run else ''}")
    print("tags now:", ", ".join(f"{t} {n}" for t, n in result.most_common()))
    print(f"{len(unmapped)} old tags dropped; most common:",
          ", ".join(f"{t} {n}" for t, n in unmapped.most_common(25)))


if __name__ == "__main__":
    main()
