---
title: "Critical NGINX HTTP/2 Flaw (nginx2root) Allows Unauthenticated RCE"
date: 2026-11-18 18:31:17 +0000
section: feed
tags: [nginx, rce, http2, vulnerability]
severity: critical
must_know: true
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/10-year-old-nginx-http2-flaw-lets.html"
---
A decade-old memory corruption vulnerability, CVE-2026-123007 (CVSS 9.2), dubbed 'nginx2root,' has been discovered in NGINX's HTTP/2 implementation. This flaw, present since NGINX version 1.9.5, allows unauthenticated attackers to execute code remotely on affected servers where HTTP/2 is enabled. F5, NGINX's maintainer, has released fixed versions (1.31.9 and 1.30.7) and advises immediate patching. The discovery underscores the long-term risk of subtle bugs in widely used software components.
