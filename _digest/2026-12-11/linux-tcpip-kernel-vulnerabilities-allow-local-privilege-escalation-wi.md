---
title: "Linux TCP/IP Kernel Vulnerabilities Allow Local Privilege Escalation Without Namespaces"
date: 2026-12-10 16:23:21 +0000
section: feed
tags: [vulnerability, kernel, linux]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/two-new-linux-tcpip-bugs-give-low.html"
---
Security researcher Hyunwoo Kim has disclosed two critical vulnerabilities residing within the Linux kernel's TCP/IP networking stack. These flaws allow unprivileged local users to successfully elevate privileges to root on unpatched systems without requiring user namespace capabilities. Maintainers have already integrated fixes into main Linux branches, prompting downstream administrators to apply updates.
