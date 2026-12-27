---
title: "Adminer Patches Critical Pre-Auth RCE Flaw in PostgreSQL Connection Handler"
date: 2026-12-25 15:53:47 +0000
section: feed
tags: [vulnerability, appsec, web]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/adminer-fixes-critical-pre-auth-rce.html"
---
Database management tool Adminer released version 6.3.4 to address a critical pre-authentication remote code execution vulnerability rated 9.8 out of 10. The flaw resides within the PostgreSQL connection functionality, permitting unauthenticated visitors to execute code on the underlying web server via the login interface. Maintainers warned that official Docker images ship with the vulnerable version by default. Users are strongly advised to update their deployments immediately.
