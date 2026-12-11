---
layout: page
icon: fas fa-tags
order: 7
title: TAGS
digest_tag_index: true
---

{%- if page.digest_active_tag -%}
<p class="digest-intro">Everything tagged <strong>{{ page.digest_active_tag | escape }}</strong>, across News, Skill Building, People and my writeups, newest first.</p>
{%- else -%}
<p class="digest-intro">Every topic used across the site. Pick one to see everything on it from every section: news, skill-building reads, people's posts and my own writeups.</p>
{%- endif %}

{% include digest-tags.html base="/tags/" all_label="all topics" %}

{% if page.digest_active_tag %}
{% include digest-list.html items=page.digest_items show_section=true %}
{% include digest-pager.html %}
{% endif %}

<script>
  (function () {
    var link = document.querySelector('#breadcrumb span:first-child a');
    if (link) { link.textContent = 'Digest'; link.setAttribute('href', '{{ "/" | relative_url }}'); }
  })();
</script>
