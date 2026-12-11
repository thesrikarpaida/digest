---
layout: page
icon: fas fa-star
order: 1
title: TOP PICKS
digest_paginate: must_know
---

<p class="digest-intro">The highest-impact items, pulled from every section: the biggest news stories, plus the standout Skill Building read and People post each week. The line under each one says where it came from.</p>

{% include digest-list.html items=page.digest_items show_section=true %}
{% include digest-pager.html %}

<script>
  (function () {
    var link = document.querySelector('#breadcrumb span:first-child a');
    if (link) { link.textContent = 'Digest'; link.setAttribute('href', '{{ "/" | relative_url }}'); }
  })();
</script>
