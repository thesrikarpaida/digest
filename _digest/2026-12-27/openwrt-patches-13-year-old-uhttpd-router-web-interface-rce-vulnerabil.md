---
title: "OpenWrt Patches 13-Year-Old uhttpd Router Web Interface RCE Vulnerability"
date: 2026-12-22 08:51:20 +0000
section: feed
tags: [vulnerability, network, hardware]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/openwrt-patches-13-year-old-router-web.html"
---
OpenWrt released version 25.12.7 to resolve a 13-year-old critical flaw in the uhttpd web server component. The vulnerability allowed remote attackers capable of reaching the router interface to execute arbitrary shell commands as root without authentication. While default firewall rules block external access to the web service, misconfigured or exposed devices remain at high risk. Users are urged to update their firmware promptly.
