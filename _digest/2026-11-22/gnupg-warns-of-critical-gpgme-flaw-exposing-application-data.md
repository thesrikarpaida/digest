---
title: "GnuPG Warns of Critical GPGME Flaw Exposing Application Data"
date: 2026-11-21 11:05:53 +0000
section: feed
tags: [gnupg, gpgme, vulnerability, data-theft]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/gnupg-warns-critical-gpgme-flaw-could.html"
---
GnuPG has issued a warning about a critical memory bug (CVE-2026-129975) in GPGME, the standard library used by applications for GnuPG integration. This flaw can be triggered by a malicious OpenPGP key containing an unusually long user ID. Successful exploitation could lead to data theft from affected applications. GnuPG has released fixed versions (GPGME before 2.3.0) and urges all users to update promptly.
