---
title: "Microsoft Warns of Unpatched Windows SMB Flaw Bypassing AES-GMAC Signing"
date: 2026-12-24 06:32:03 +0000
section: feed
tags: [vulnerability, windows, network]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/microsoft-warns-of-unpatched-smb-flaw.html"
---
Microsoft disclosed an unpatched vulnerability in Windows 11 and Windows Server affecting Server Message Block (SMB) network file-sharing protocols. An attacker capable of intercepting network traffic can bypass AES-GMAC session signing to forge messages, read files, and modify data without valid credentials. While official patches are pending, Microsoft has released temporary mitigations to protect vulnerable systems. Administrators should review SMB hardening guidelines immediately.
