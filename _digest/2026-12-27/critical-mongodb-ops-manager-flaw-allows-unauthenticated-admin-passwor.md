---
title: "Critical MongoDB Ops Manager Flaw Allows Unauthenticated Admin Password Resets"
date: 2026-12-23 16:09:00 +0000
section: feed
tags: [vulnerability, appsec, identity]
severity: critical
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/critical-mongodb-ops-manager-flaw-lets.html"
---
MongoDB patched a critical vulnerability, CVE-2026-155101, impacting Ops Manager instances that allow default self-registration for new users. The flaw enables unauthenticated attackers to overwrite passwords for local accounts, including the highly privileged Global Owner account. Exploitation grants full administrative control over the management console. Organizations running affected configurations are urged to disable self-registration and apply patches immediately.
