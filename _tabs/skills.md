---
layout: page
icon: fas fa-graduation-cap
order: 3
title: SKILL BUILDING
digest_paginate: skills
digest_tag_pages: true
---

<p class="digest-intro">Write-ups, techniques and tool walkthroughs worth learning from, picked from lab and research-team blogs for the areas I'm building in: AI security, offensive security, exploitation and RE, DFIR and detection, cloud, OT and hardware. Each is tagged by topic and level.</p>

{% include digest-tags.html base="/skills/" %}
{% include digest-list.html items=page.digest_items %}
{% include digest-pager.html %}

<script>
  (function () {
    var link = document.querySelector('#breadcrumb span:first-child a');
    if (link) { link.textContent = 'Digest'; link.setAttribute('href', '{{ "/" | relative_url }}'); }
  })();
</script>
