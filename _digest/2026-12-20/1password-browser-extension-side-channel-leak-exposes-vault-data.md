---
title: "1Password Browser Extension Side-Channel Leak Exposes Vault Data"
date: 2026-12-18 19:54:51 +0000
section: feed
tags: [vulnerability, web, appsec]
severity: high
must_know: false
sources:
  - title: "BleepingComputer"
    url: "https://www.bleepingcomputer.com/news/security/side-channel-attack-could-leak-1password-vault-data-to-any-site/"
---
A high-severity side-channel vulnerability in the default configuration of the 1Password browser extension allowed arbitrary visited websites to extract sensitive information. Exposed data fields included user names, email addresses, and stored credit card details whenever the user's vault remained unlocked. The discovery underscores the risk of timing and side-channel exposures within browser-based credential managers. Users and administrators should ensure their extension versions are updated to mitigate the risk.
