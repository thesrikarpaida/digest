#!/usr/bin/env ruby
#
# Paginates listings of the `digest` collection (jekyll-paginate only handles
# site.posts). A page or tab opts in with front matter:
#
#   digest_paginate: feed        # a `section` value, or "must_know" for Top Picks
#   digest_tag_pages: true       # optional: also build one listing per tag
#
# Page 1 renders at the page's own URL; pages 2..N are generated at
# <url>page/N/. Each gets `page.digest_items` (that page's slice, newest first)
# and `page.digest_pager` (consumed by _includes/digest-pager.html).
# Page size comes from `digest_per_page` in _config.yml.
#
# With `digest_tag_pages: true`, every tag used in that section also gets its
# own paginated listing at <url>tags/<tag>/ (page 2.. at <url>tags/<tag>/page/N/).
# All of those pages get `page.digest_tags` (a list of {name, count, url},
# most used first) for the tag chips, and tag pages get `page.digest_active_tag`.
#
# A page with `digest_tag_index: true` (the TAGS tab) is the site-wide index:
# it gets `page.digest_tags` for every tag used by any digest item or blog
# post, and each tag gets a listing at /tags/<tag>/ (page 2.. at
# /tags/<tag>/page/N/) mixing all sections, newest first. This replaces
# jekyll-archives' tag pages, which only knew about blog posts.

module DigestPaginator
  class Generator < Jekyll::Generator
    safe true
    priority :lowest

    def generate(site)
      digest = site.collections['digest']
      return unless digest

      per_page = (site.config['digest_per_page'] || 25).to_i
      sources = site.pages + site.collections.values.flat_map(&:docs)

      sources.select { |s| s.data['digest_tag_index'] }.each do |source|
        build_tag_index(site, source, digest.docs + site.posts.docs, per_page)
      end

      sources.select { |s| s.data['digest_paginate'] }.each do |source|
        filter = source.data['digest_paginate'].to_s
        items = digest.docs.select do |doc|
          filter == 'must_know' ? doc.data['must_know'] == true : doc.data['section'] == filter
        end
        items = items.sort_by(&:date).reverse
        base = source.url.end_with?('/') ? source.url : "#{source.url}/"

        tags = nil
        if source.data['digest_tag_pages']
          counts = Hash.new(0)
          items.each { |doc| Array(doc.data['tags']).each { |t| counts[t.to_s] += 1 } }
          tags = counts.sort_by { |name, count| [-count, name] }.map do |name, count|
            { 'name' => name, 'count' => count, 'url' => "#{base}tags/#{Jekyll::Utils.slugify(name)}/" }
          end
        end

        paginate(site, source, items, base, per_page, first_is_source: true, tags: tags)

        next unless tags

        tags.each do |tag|
          tagged = items.select { |doc| Array(doc.data['tags']).map(&:to_s).include?(tag['name']) }
          paginate(site, source, tagged, tag['url'], per_page,
                   first_is_source: false, tags: tags, active_tag: tag['name'])
        end
      end
    end

    private

    def build_tag_index(site, source, docs, per_page)
      counts = Hash.new(0)
      docs.each { |doc| Array(doc.data['tags']).each { |t| counts[t.to_s] += 1 } }
      tags = counts.sort_by { |name, count| [-count, name] }.map do |name, count|
        { 'name' => name, 'count' => count, 'url' => "/tags/#{Jekyll::Utils.slugify(name)}/" }
      end
      source.data['digest_tags'] = tags
      sorted = docs.sort_by(&:date).reverse
      tags.each do |tag|
        tagged = sorted.select { |doc| Array(doc.data['tags']).map(&:to_s).include?(tag['name']) }
        paginate(site, source, tagged, tag['url'], per_page,
                 first_is_source: false, tags: tags, active_tag: tag['name'])
      end
    end

    def paginate(site, source, items, base, per_page, first_is_source:, tags: nil, active_tag: nil)
      slices = items.each_slice(per_page).to_a
      slices = [[]] if slices.empty?
      page_url = ->(n) { n == 1 ? base : "#{base}page/#{n}/" }

      slices.each_with_index do |slice, i|
        num = i + 1
        target = num == 1 && first_is_source ? source : build_page(site, source, page_url.call(num))
        target.data['digest_items'] = slice
        target.data['digest_tags'] = tags if tags
        target.data['digest_active_tag'] = active_tag if active_tag
        target.data['digest_pager'] = {
          'page' => num,
          'total_pages' => slices.size,
          'total_items' => items.size,
          'previous_page_path' => num > 1 ? page_url.call(num - 1) : nil,
          'next_page_path' => num < slices.size ? page_url.call(num + 1) : nil,
          'page_paths' => (1..slices.size).map { |n| page_url.call(n) }
        }
      end
    end

    # Clone the source's raw (unrendered) content and front matter into a new
    # page at `url`, so it renders through the same template and layout.
    def build_page(site, source, url)
      page = Jekyll::PageWithoutAFile.new(site, site.source, url, "index#{File.extname(source.path)}")
      page.content = source.content
      page.data = source.data.dup
      page.data['permalink'] = url
      page.data.delete('redirect_from')
      site.pages << page
      page
    end
  end
end
