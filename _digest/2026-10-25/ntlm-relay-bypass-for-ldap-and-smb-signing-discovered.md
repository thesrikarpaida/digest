---
title: "NTLM Relay Bypass for LDAP and SMB Signing Discovered"
date: 2026-10-23 16:08:20 +0000
section: deep-dives
tags: [ntlm-relay, ldap, smb, authentication]
severity: high
must_know: false
sources:
  - title: "SpecterOps"
    url: "https://specterops.io/blog/2026/10/23/ldap-signing-bypass-ntlm-relay/"
---
Researchers at SpecterOps have discovered a novel NTLM relay bypass technique that affects both LDAP and SMB signing. Previously thought to protect against NTLM relay attacks, these protocols can still be targeted through re-authentication on an attacker-controlled connection. While signing is enforced, it occurs with the attacker's known session key. Microsoft quietly patched SMB in September 2026 and LDAP in October, highlighting a significant vulnerability in widely used authentication mechanisms.
