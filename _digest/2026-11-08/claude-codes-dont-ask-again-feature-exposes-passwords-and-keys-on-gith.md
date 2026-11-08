---
title: "Claude Code's 'Don't Ask Again' Feature Exposes Passwords and Keys on GitHub"
date: 2026-11-07 06:44:17 +0000
section: feed
tags: [ai, data-leak, credentials, github]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/claude-codes-dont-ask-again-file.html"
---
A critical security oversight in Anthropic's Claude Code AI assistant has led to the exposure of passwords and API keys in public GitHub repositories. When users select 'Yes, and don't ask again' for commands containing secrets, Claude Code saves these verbatim in project settings files. Apiiro reported finding 1,122 public instances of such exposures, posing a significant risk for credential compromise.
