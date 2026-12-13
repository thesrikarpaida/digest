---
title: "Microsoft Details Turla ShadowWraith Backdoor Compiling C# in Memory"
date: 2026-12-12 09:44:28 +0000
section: deep-dives
tags: [malware, windows, threat-intel]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/microsoft-details-shadowwraith-windows.html"
---
Microsoft threat intelligence analysts published technical details on ShadowWraith, a sophisticated Windows backdoor attributed to the Russian Turla espionage group. The malware dynamically compiles and executes raw C# source code provided directly by operators in memory, avoiding traditional file-based artifacts on disk. This living-off-the-land capability allows attackers to alter backdoor behavior post-infection to evade standard detection signatures.
