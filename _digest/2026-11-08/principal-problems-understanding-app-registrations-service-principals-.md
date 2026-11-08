---
title: "Principal Problems: Understanding App Registrations, Service Principals, and Multi-Tenant App Risks"
date: 2026-11-06 17:00:00 +0000
section: deep-dives
tags: [azure-ad, cloud-security, identity-management, credential-theft]
severity: medium
must_know: false
sources:
  - title: "SpecterOps"
    url: "https://specterops.io/blog/2026/11/06/app-registrations-vs-service-principals/"
---
SpecterOps details the critical distinction between Azure AD app registrations and service principals, highlighting how a single stolen credential in a multi-tenant application can impact over 100 tenants. App registrations serve as the blueprint and hold credentials in a home tenant, while service principals are the identities with permissions in every tenant using the app. This deep dive explains the hidden risks of multi-tenant apps and the cascading effect of credential compromise.
