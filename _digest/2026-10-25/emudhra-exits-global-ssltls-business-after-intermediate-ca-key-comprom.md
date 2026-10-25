---
title: "eMudhra Exits Global SSL/TLS Business After Intermediate CA Key Compromise"
date: 2026-10-22 18:12:43 +0000
section: feed
tags: [certificate-authority, ssltls, cryptography]
severity: critical
must_know: true
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/10/emudhra-to-exit-global-ssltls-business.html"
---
Indian certificate authority (CA) eMudhra is withdrawing from its global SSL/TLS certificate business after a researcher demonstrated the recovery of private keys for eight of its intermediate CA certificates. A flaw in the key generation process allowed attackers to derive these keys, potentially enabling the issuance of fraudulent TLS or code-signing certificates. Major platform vendors like Chrome, Mozilla, and Apple have already revoked and blocked the affected certificates, highlighting the severity of this trust compromise.
