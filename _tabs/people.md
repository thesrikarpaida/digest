---
layout: page
icon: fas fa-user-pen
order: 4
title: PEOPLE
digest_paginate: people
digest_tag_pages: true
---

<p class="digest-intro">New posts from blogs written by individual people: researchers, builders and a few folks I've met. Listed lightly filtered and credited to the author, so it's a way to follow people, not just stories.</p>

{% include digest-tags.html base="/people/" %}
{% include digest-list.html items=page.digest_items %}
{% include digest-pager.html %}

<script>
  (function () {
    var link = document.querySelector('#breadcrumb span:first-child a');
    if (link) { link.textContent = 'Digest'; link.setAttribute('href', '{{ "/" | relative_url }}'); }
  })();
</script>
