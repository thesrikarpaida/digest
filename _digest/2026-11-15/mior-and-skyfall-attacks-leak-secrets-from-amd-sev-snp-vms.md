---
title: "Mior and Skyfall Attacks Leak Secrets from AMD SEV-SNP VMs"
date: 2026-11-13 15:27:05 +0000
section: feed
tags: [amd, sev-snp, virtualization, side-channel]
severity: high
must_know: false
sources:
  - title: "The Hacker News"
    url: "https://thehackernews.com/2026/11/new-mior-and-skyfall-attacks-let-rogue.html"
---
Two new attacks, Mior and Skyfall, allow malicious cloud hosts to read data from AMD SEV-SNP-protected virtual machines (VMs), which are designed to isolate guest data from the hypervisor. Mior can also modify VM memory and forge signed reports of the VM's software state. Both attacks require control of the server's hypervisor, with Mior additionally needing control of the server's BIOS. These findings highlight new challenges for confidential computing in multi-tenant cloud environments.
