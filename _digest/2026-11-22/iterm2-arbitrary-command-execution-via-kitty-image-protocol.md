---
title: "iTerm2 Arbitrary Command Execution via Kitty Image Protocol"
date: 2026-11-21 00:00:00 +0000
section: feed
tags: [iterm2, rce, terminal, vulnerability]
severity: high
must_know: false
sources:
  - title: "ii4gsp"
    url: "https://ii4gsp.github.io/iterm2-rce/"
---
A logic bug in iTerm2's Kitty image protocol implementation allows for arbitrary command execution. The vulnerability occurs in the file transmit error response path, where an APC escape sequence embedded in a crafted file path can be interpreted as command separators by the shell. This flaw is 100% reproducible and does not rely on memory corruption or race conditions. Users of iTerm2 should update to patched versions to mitigate this risk.
