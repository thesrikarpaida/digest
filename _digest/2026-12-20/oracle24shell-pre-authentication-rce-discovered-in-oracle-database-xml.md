---
title: "Oracle24Shell: Pre-Authentication RCE Discovered in Oracle Database XML DB"
date: 2026-12-18 00:00:00 +0000
section: feed
tags: [vulnerability, appsec]
severity: critical
must_know: false
sources:
  - title: "Datadog Security Labs"
    url: "https://securitylabs.datadoghq.com/articles/oracle24shell-pre-authentication-rce-oracle-database/"
---
Datadog Security Research detailed CVE-2026-127507, a pre-authentication remote code execution vulnerability residing in Oracle Database XML DB since 2002. Dubbed Oracle24Shell, the flaw allows unauthenticated attackers to achieve command execution in default database configurations. Oracle addressed the vulnerability as part of its regular Critical Patch Update. Security teams should audit database exposure and review crash telemetry for indicators of compromise.
