---
title: "WHMCS SQL Injection Exposes Customer Data and Admin Hashes"
date: 2026-11-24 10:44:49 +0000
section: feed
tags: [whmcs, sql-injection, data-breach, unauthenticated]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/microsoft-fixes-azure-api-management.html"
---
A critical SQL injection vulnerability in WHMCS's shopping cart, a popular billing and automation platform for web hosting companies, allows unauthenticated attackers to retrieve customer records and administrator password hashes. This flaw requires no login and was disclosed alongside two other client-side vulnerabilities. Immediate patching is crucial for any organization using WHMCS to prevent data exposure.
