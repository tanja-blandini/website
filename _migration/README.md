# Wix blog and news migration

Source: www.tanjablandiniyourrealestateangel.com (Wix), exported 2026-12-11 from its sitemaps
(`blog-posts-sitemap.xml`: 181 posts, `dynamic-news_...-sitemap.xml`: 71 news items).

- Blog posts keep their exact Wix slugs: `/post/<slug>/`.
- News items move from `/news/<slug-with-punctuation>` to `/news/<clean-slug>/` (Wix slugs held `?`, `:`, `,` and `’`).
- The 4 posts already on this site (trilingual versions) were kept as they are and not overwritten.
- Images are self-hosted in `/images/blog/`, resized to max 1400px.
- `wix-redirects.csv` lists every old Wix path and its new URL (255 rows). Import it in Wix
  (SEO > URL Redirect Manager > Import CSV) or turn it into Cloudflare redirect rules when the old domain points here.

`build.py SITE EXPORT_JSON IMAGE_MAP_JSON` regenerates the pages, `/blog-1/`, `/news/` and the sitemap from the export.
This folder starts with `_`, so GitHub Pages (Jekyll) does not publish it.
