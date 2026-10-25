---
title: "Critical Flaw in Python's Pillow Image Library Allows Code Execution"
date: 2026-10-23 09:36:00 +0000
section: feed
tags: [python, rce, image-processing, vulnerability]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/10/critical-flaw-in-pythons-popular-pillow.html"
---
Pillow, the most popular image processing library for Python, contains a critical vulnerability (CVE-2026-112900) that allows remote code execution. The flaw lies in how Pillow handles EPS images; it passes the file's name directly to Ghostscript without proper sanitization. A specially crafted EPS image can trick Pillow into executing arbitrary operating system commands on the server, posing a significant risk to applications processing user-supplied images.
