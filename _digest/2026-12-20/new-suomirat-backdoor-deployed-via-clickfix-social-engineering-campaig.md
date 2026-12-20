---
title: "New SUOMIRAT Backdoor Deployed via ClickFix Social Engineering Campaigns"
date: 2026-12-18 17:45:31 +0000
section: feed
tags: [malware, threat-intel, phishing]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/new-rust-based-suomirat-backdoor-with.html"
---
Elastic Security Labs uncovered a new Rust-based backdoor dubbed SUOMIRAT being distributed via ClickFix social engineering lures on compromised WordPress sites. The threat actor uses the KongTuke traffic distribution system to serve malicious loader DLLs that decrypt and manually map the Rust agent directly into memory. The backdoor features advanced worming capabilities for lateral movement within compromised environments. Organizations should bolster endpoint detection around memory-mapped execution vectors.
