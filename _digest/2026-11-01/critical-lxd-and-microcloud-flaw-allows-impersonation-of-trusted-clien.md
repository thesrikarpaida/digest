---
title: "Critical LXD and MicroCloud Flaw Allows Impersonation of Trusted Clients"
date: 2026-11-01 08:51:31 +0000
section: feed
tags: [lxd, microcloud, vulnerability, impersonation]
severity: critical
must_know: true
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/critical-lxd-and-microcloud-flaw-cvss.html"
---
A critical vulnerability (CVSS 10.0) has been discovered in Canonical's LXD and MicroCloud, enabling attackers to impersonate trusted clients without their private key. By accessing the HTTPS API and possessing a client's public certificate, an attacker can gain full control over the cluster and its virtual machines. This flaw highlights the importance of securing API endpoints and carefully managing client certificates in container environments.
