---
title: "PyMilvus Python SDK Compromised in Software Supply Chain Attack"
date: 2026-12-22 14:53:38 +0000
section: feed
tags: [supply-chain, malware, cloud]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/hackers-abuse-pymilvus-release-pipeline.html"
---
Maintainers and security researchers warned that version 3.0.6 of the PyMilvus Python package shipped with a credential-stealing payload injected via the official release pipeline. The malicious update targeted developer credentials for cloud and AI infrastructure environments. Multiple security vendors flagged the supply chain compromise, prompting emergency package removal from PyPI. Developers who installed the affected version are advised to rotate sensitive API keys and credentials immediately.
