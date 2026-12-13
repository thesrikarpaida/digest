---
title: "WordPress Plugin Notification Feeds Poisoned to Create Rogue Admin Accounts"
date: 2026-12-09 11:07:42 +0000
section: feed
tags: [supply-chain, web, appsec]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/hackers-poison-wordpress-plugin.html"
---
Threat actors poisoned the remote notification feeds associated with eight plugins within the ExtendThemes WordPress ecosystem to silently create unauthorized administrator accounts. Rather than tampering with source code hosted directly on WordPress.org, attackers hijacked the external communication channels to execute malicious JavaScript. Website administrators running affected plugins must audit user databases for rogue accounts and update their software configurations.
