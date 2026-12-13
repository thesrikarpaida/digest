---
title: "Linux Kernel Patch Addresses 9-Year-Old TCP Port Hijacking Vulnerability"
date: 2026-12-08 11:20:18 +0000
section: feed
tags: [vulnerability, linux, kernel]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/linux-issues-2300-cve-notices-in-2.html"
---
The Linux kernel maintainers disclosed a legacy security flaw, tracked as CVE-2026-143532, that has persisted in the operating system for nearly a decade. The vulnerability allows an unprivileged local user to hijack an active TCP listening port from another user's service, successfully intercepting incoming socket connections intended for the legitimate application. The bug was disclosed alongside a massive batch of over 2,300 CVE notices issued across a two-week span.
