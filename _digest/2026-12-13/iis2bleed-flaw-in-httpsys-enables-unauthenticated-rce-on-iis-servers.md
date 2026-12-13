---
title: "IIS2Bleed Flaw in HTTP.sys Enables Unauthenticated RCE on IIS Servers"
date: 2026-12-09 07:04:21 +0000
section: deep-dives
tags: [vulnerability, windows, web]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/iis2bleed-researchers-turn-75-rated.html"
---
Security researchers demonstrated that a memory-disclosure flaw in Windows HTTP.sys—the web driver answering requests for IIS—can be weaponized to achieve unauthenticated remote code execution. Dubbed 'IIS2Bleed', the vulnerability leaks server memory over the network, exposing sensitive ASP.NET cryptographic keys. Attackers can leverage these extracted secrets to sign code and execute commands without valid authentication credentials.
