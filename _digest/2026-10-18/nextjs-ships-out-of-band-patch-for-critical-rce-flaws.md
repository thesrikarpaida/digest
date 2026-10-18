---
title: "Next.js Ships Out-of-Band Patch for Critical RCE Flaws"
date: 2026-10-15 12:28:13 +0000
section: feed
tags: [nextjs, rce, vulnerability, web-development]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/10/nextjs-ships-out-of-band-patch-for-two.html"
---
Next.js has released an out-of-band security update to address two critical remote code execution (RCE) flaws and a high-severity denial-of-service vulnerability. One RCE flaw affects React Server Components, while the other is in librsvg, used for SVG image handling via the 'sharp' package. These unauthenticated RCE vulnerabilities are severe, and immediate patching to versions 11.4.10, 11.3.19, and 10.6.19 is strongly recommended.
