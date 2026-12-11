---
title: "Intel Researchers Demonstrate Etherscape VM Escape via Network Card Drivers"
date: 2026-12-11 09:33:14 +0000
section: deep-dives
tags: [vulnerability, hardware, cloud]
severity: high
must_know: false
sources:
  - title: "SecurityWeek"
    url: "https://www.securityweek.com/intels-etherscape-attack-turns-network-cards-into-a-vm-escape-route/"
---
Intel's internal security team has published research detailing Etherscape, a novel attack vector enabling malicious cloud tenants to achieve guest-to-host virtual machine escapes. By abusing vulnerabilities within network interface card drivers, attackers can successfully execute arbitrary code directly within the host hypervisor kernel. The research emphasizes the expanding attack surface presented by complex hardware virtualization layers.
