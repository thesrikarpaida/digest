---
title: "Barracuda Email Security Gateway Flaws Allow Pre-Auth Remote Root Access"
date: 2026-11-06 05:39:10 +0000
section: deep-dives
tags: [rce, barracuda, email-security, zero-day]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/experts-demonstrate-barracuda-email.html"
---
Two vulnerabilities in Barracuda's Email Security Gateway (ESG) can be chained to achieve unauthenticated remote root access. CVE-2026-116606 is an authorization bypass, and CVE-2026-111560 allows arbitrary file restoration, leading to root command execution without login. Barracuda has released patches, and watchTowr Labs has published a detailed write-up of the exploit chain, urging immediate updates for affected appliances.
