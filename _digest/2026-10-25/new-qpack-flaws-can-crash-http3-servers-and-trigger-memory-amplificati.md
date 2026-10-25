---
title: "New QPACK Flaws Can Crash HTTP/3 Servers and Trigger Memory Amplification"
date: 2026-10-22 06:38:31 +0000
section: feed
tags: [http3, qpack, dos, memory-amplification]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/10/new-qpack-flaws-can-crash-http3-servers.html"
---
Security firm FoxIO has disclosed new QPACK flaws that can crash many HTTP/3 web servers with a single unauthenticated connection. By sending a small batch of crafted, compressed HTTP headers, an attacker can force the server to expand them into a much larger memory footprint, leading to up to 4,000-fold memory amplification. This can exhaust server resources and cause a denial of service, impacting the availability of HTTP/3 services.
