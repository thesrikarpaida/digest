---
title: "Unauthenticated RCE in JetBrains TeamCity Enables Build Agent Hijacking"
date: 2026-12-03 06:44:42 +0000
section: feed
tags: [supply-chain, vulnerability]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/critical-jetbrains-teamcity-flaw-lets.html"
---
JetBrains has disclosed a critical security flaw, CVE-2026-136858, impacting on-premises installations of TeamCity with a CVSS score of 9.1. An unauthenticated attacker capable of network reachability can exploit the vulnerability to bypass authentication mechanisms and completely take over authorized build agents. Organizations utilizing TeamCity are urged to apply patches immediately to prevent unauthorized code execution within CI/CD pipelines.
