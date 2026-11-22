---
title: "Ruby Fixes 7 Memory Safety Flaws, Including 'Ruby2Shell' RCE"
date: 2026-11-19 08:42:11 +0000
section: feed
tags: [ruby, rce, memory-safety, vulnerability]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/ruby-releases-fixes-for-7-regex-and.html"
---
Ruby has released patches for seven memory-safety vulnerabilities found in its regular expression engine and string case-conversion code. Five of these flaws, including the critical 'Ruby2Shell' vulnerability, have proof-of-concept exploits demonstrating remote code execution (RCE) capabilities, particularly affecting default Rails and Sinatra applications without authentication. Users are urged to update to the fixed Ruby versions immediately. Cloudflare has also deployed WAF rules to protect against 'Ruby2Shell' exploitation.
