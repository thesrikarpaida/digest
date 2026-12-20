---
title: "WebRTC Skimmer Campaign Abuses Major CDNs to Steal Payment Data"
date: 2026-12-17 12:57:41 +0000
section: feed
tags: [malware, web, supply-chain]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/hackers-abuse-jsdelivr-and-lowes-cdns.html"
---
Researchers uncovered an e-commerce skimming campaign abusing trusted content delivery networks, including jsDelivr and Lowe's CDNs, to host malicious JavaScript disguised as popular frontend libraries. The script opens a WebRTC data channel over UDP port 40000 to dynamically receive and execute payment card skimming payloads. Over 200 online stores have been confirmed to load the malicious resource. E-commerce platforms must implement strict Content Security Policies to detect unauthorized WebRTC connections.
