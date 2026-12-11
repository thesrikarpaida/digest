---
title: "Unpatched Arbitrary Code Execution Flaws Found in Popular Python orjson Library"
date: 2026-12-10 17:43:18 +0000
section: feed
tags: [vulnerability, supply-chain, appsec]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/12/python-library-with-238-million-monthly.html"
---
Security firms Trail of Bits and OpenAI have identified unpatched critical vulnerabilities in orjson, a widely utilized Python JSON parsing library boasting hundreds of millions of monthly downloads. Attackers can exploit serialization flows to execute arbitrary code or manipulate data parsed by downstream applications. Because an official patch has not yet been released, developers handling untrusted inputs are advised to implement strict compensatory controls.
