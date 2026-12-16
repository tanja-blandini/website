#!/usr/bin/env python3
"""Publish scheduled blog posts.

Each post waits in _scheduled/ as a Markdown file with a short header (see _scheduled/_TEMPLATE.md).
When its date and time arrive (Houston time; 5 AM if no time is given), this script:
  1. builds /post/<slug>/index.html in the site's blog layout,
  2. adds it to the top of /blog-1/ (and updates the article count and year links),
  3. adds it to sitemap.xml,
  4. moves the Markdown file to _scheduled/published/.

usage:
  publish_scheduled.py            publish every post whose date is today or earlier
  publish_scheduled.py --check    only validate every scheduled post, publish nothing
  publish_scheduled.py --preview FILE   build one post now into _preview/ (not published) to look at it
"""
import datetime, html, json, os, re, shutil, sys
from zoneinfo import ZoneInfo

import markdown

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(SITE, '_scheduled')
DONE = os.path.join(QUEUE, 'published')
BASE = 'https://www.tanjablandini.com'
TZ = ZoneInfo('America/Chicago')
SUFFIX = ' | Tanja Blandini'
REQUIRED = ('title', 'date', 'cover', 'cover_alt')


def esc(s): return html.escape(s or '', quote=True)
def strip_tags(s): return html.unescape(re.sub(r'<[^>]+>', '', s or '')).strip()
def fmt_date(d): return d.strftime('%B %-d, %Y')


def slugify(s):
    s = re.sub(r"[’'‘]", '', s.lower())
    s = re.sub(r'[^a-z0-9]+', '-', s)
    return s.strip('-')[:100].rstrip('-')


def read_post(path):
    raw = open(path, encoding='utf-8').read().lstrip('﻿')
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', raw, re.S)
    if not m:
        raise ValueError('the file must start with a header between two --- lines')
    meta = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        k, sep, v = line.partition(':')
        if not sep:
            raise ValueError(f'header line without a colon: {line!r}')
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in '"\'':
            v = v[1:-1]
        meta[k.strip().lower()] = v
    return meta, m.group(2).strip()


def validate(path, meta, body):
    errs = []
    for k in REQUIRED:
        if not meta.get(k):
            errs.append(f'missing "{k}"')
    try:
        meta['_date'] = datetime.date.fromisoformat(meta.get('date', ''))
    except ValueError:
        errs.append(f'date must look like 2026-12-24, got {meta.get("date")!r}')
    t = (meta.get('time') or '5:00 am').strip().lower().replace('.', '')
    tm = re.fullmatch(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', t)
    if tm and int(tm.group(1)) <= (12 if tm.group(3) else 23) and int(tm.group(2) or 0) < 60:
        h = int(tm.group(1)) % 12 + (12 if tm.group(3) == 'pm' else 0) if tm.group(3) else int(tm.group(1))
        meta['_time'] = datetime.time(h, int(tm.group(2) or 0))
    else:
        errs.append(f'time must look like 1:30 pm or 13:30 (Houston time), got {meta.get("time")!r}')
    cover = meta.get('cover', '')
    if cover and not cover.startswith('http'):
        if not cover.startswith('/'):
            cover = meta['cover'] = '/' + cover
        if not os.path.exists(os.path.join(SITE, cover.lstrip('/'))):
            errs.append(f'cover image {cover} is not in the repository (upload it to images/blog/ first)')
    seo = meta.get('seo_title') or meta.get('title', '')
    if len(seo + SUFFIX) > 60:
        errs.append(f'browser-tab title is {len(seo + SUFFIX)} characters with "{SUFFIX.strip()}" added; '
                    f'add a seo_title of {60 - len(SUFFIX)} characters or less')
    for k in ('description', 'excerpt'):
        if len(meta.get(k, '')) > 160:
            errs.append(f'{k} is over 160 characters')
    if len(body) < 200:
        errs.append('the post body is empty or very short')
    slug = meta.get('slug') or slugify(meta.get('title', ''))
    meta['_slug'] = slug
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug or ''):
        errs.append(f'slug {slug!r} may only use lowercase letters, numbers and dashes')
    elif os.path.exists(os.path.join(SITE, 'post', slug)) and not meta.get('_preview'):
        errs.append(f'a post already lives at /post/{slug}/; pick another title or set a slug')
    return errs


def render_body(body):
    h = markdown.markdown(body, extensions=['extra', 'sane_lists'], output_format='html')
    h = re.sub(r'<img ([^>]*?)\s*/?>', lambda m: f'<img {m.group(1)} loading="lazy">' if 'loading=' not in m.group(1) else m.group(0), h)

    def ext(m):
        href = m.group(1)
        if href.startswith('http') and 'tanjablandini.com' not in href:
            return f'<a href="{href}" rel="noopener" target="_blank">'
        return m.group(0)
    h = re.sub(r'<a href="([^"]*)">', ext, h)
    return h.replace('\n', '')


def layout():
    tpl = open(os.path.join(SITE, 'blog-1/index.html'), encoding='utf-8').read()
    head_common = re.search(r'(<link rel="icon".*?<link rel="stylesheet" href="/style\.css[^"]*">)', tpl, re.S).group(1)
    header = tpl[tpl.index('<body>'):tpl.index('<section class="page-hero"')]
    footer = tpl[tpl.index('</main>') + len('</main>'):]
    return head_common, header, footer


def build_page(meta, body_html):
    slug, d = meta['_slug'], meta['_date']
    title, seo = meta['title'], meta.get('seo_title') or meta['title']
    cover, alt = meta['cover'], meta['cover_alt']
    desc = meta.get('description') or next(
        (strip_tags(p) for p in re.findall(r'<p>(.*?)</p>', body_html, re.S) if len(strip_tags(p)) > 40), title)
    if len(desc) > 160:
        desc = desc[:157].rsplit(' ', 1)[0] + '…'
    meta['_desc'] = desc
    url = f'{BASE}/post/{slug}/'
    img = cover if cover.startswith('http') else BASE + cover
    stamp = datetime.datetime.combine(d, meta.get('_time', datetime.time(5, 0)), TZ).isoformat()
    ld = [
        {"@context": "https://schema.org", "@type": "BlogPosting", "headline": title, "datePublished": stamp,
         "dateModified": stamp, "author": {"@type": "Person", "name": "Tanja Blandini", "url": BASE + "/about-tanja-blandini/"},
         "description": desc, "image": img, "mainEntityOfPage": url},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": BASE + "/blog-1/"},
            {"@type": "ListItem", "position": 3, "name": title, "item": url}]},
    ]
    head_common, header, footer = layout()
    head = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(seo + SUFFIX)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(seo + SUFFIX)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{esc(img)}">
<meta name="twitter:card" content="summary_large_image">
{head_common}
''' + ''.join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>\n' for j in ld) + '</head>\n'
    hero = f'''<section class="page-hero" style="background-image:url('/images/interior.jpg')"><div class="wrap narrow">
<div class="eyebrow">Blog</div>
<h1>{esc(title)}</h1></div></section>
'''
    inner = ('<div class="breadcrumb"><a href="/">Home</a> / <a href="/blog-1/">Blog</a></div>\n'
             f'<p class="post-meta">By Tanja Blandini · <time datetime="{d.isoformat()}">{fmt_date(d)}</time></p>'
             f'<img class="post-cover" src="{esc(cover)}" alt="{esc(alt)}">'
             f'<div class="post-body">{body_html}</div>\n')
    cta = ('<section class="cta"><h2>Ready to talk about your next move?</h2><p>Tanja works in Italian, Spanish and English. '
           'Book a free, no-pressure consultation.</p><a class="btn" href="/contact/">Book your free consultation</a></section>')
    return head + header + hero + f'<main class="article"><div class="narrow">{inner}{cta}</div></main>' + footer


def add_to_blog_index(meta):
    path = os.path.join(SITE, 'blog-1/index.html')
    s = open(path, encoding='utf-8').read()
    start = s.index('</p>', s.index('<p class="year-jump">')) + len('</p>')
    end = s.index('\n<section class="cta">')
    items = re.findall(r'<a class="post-item".*?</a>', s[start:end], re.S)
    excerpt = meta.get('excerpt') or meta['_desc']
    if len(excerpt) > 160:
        excerpt = excerpt[:157].rsplit(' ', 1)[0] + '…'
    d = meta['_date']
    items.append(f'<a class="post-item" href="/post/{esc(meta["_slug"])}/"><img src="{esc(meta["cover"])}" alt="{esc(meta["cover_alt"])}" '
                 f'loading="lazy"><div><time datetime="{d.isoformat()}">{fmt_date(d)}</time><h3>{esc(meta["title"])}</h3>'
                 f'<p>{esc(excerpt)}</p></div></a>')
    items.sort(key=lambda it: re.search(r'<time datetime="([\d-]+)"', it).group(1), reverse=True)  # stable: same-day order kept
    out, year = [], None
    for it in items:
        y = re.search(r'<time datetime="(\d{4})', it).group(1)
        if y != year:
            if year:
                out.append('</div>')
            out.append(f'<h2 id="y{y}">{y}</h2><div class="post-list">')
            year = y
        out.append(it)
    out.append('</div>')
    years = list(dict.fromkeys(re.search(r'<time datetime="(\d{4})', it).group(1) for it in items))
    s = s[:start] + ''.join(out) + s[end:]
    s = re.sub(r'\d+ articles, newest first', f'{len(items)} articles, newest first', s, count=1)
    s = re.sub(r'<p class="year-jump">.*?</p>',
               '<p class="year-jump">Jump to: ' + ' · '.join(f'<a href="#y{y}">{y}</a>' for y in years) + '</p>', s, count=1, flags=re.S)
    open(path, 'w', encoding='utf-8').write(s)


def add_to_sitemap(meta):
    path = os.path.join(SITE, 'sitemap.xml')
    s = open(path, encoding='utf-8').read()
    d = meta['_date'].isoformat()
    s = re.sub(r'(<loc>https://www\.tanjablandini\.com/blog-1/</loc><lastmod>)[^<]*', r'\g<1>' + d, s)
    loc = f'{BASE}/post/{meta["_slug"]}/'
    if f'<loc>{loc}</loc>' not in s:
        s = s.replace('</urlset>', f'  <url><loc>{loc}</loc><lastmod>{d}</lastmod></url>\n</urlset>')
    open(path, 'w', encoding='utf-8').write(s)


def queue():
    if not os.path.isdir(QUEUE):
        return []
    return sorted(os.path.join(QUEUE, f) for f in os.listdir(QUEUE)
                  if f.endswith('.md') and not f.startswith(('_', '.')) and f.lower() != 'readme.md')


def main(argv):
    now = datetime.datetime.now(TZ)
    if argv[:1] == ['--preview']:
        meta, body = read_post(argv[1])
        meta['_preview'] = True
        errs = validate(argv[1], meta, body)
        for e in errs:
            print('  !', e)
        out = os.path.join(SITE, '_preview', meta['_slug'])
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(build_page(meta, render_body(body)))
        print('preview written to', os.path.relpath(out, SITE) + '/index.html')
        return 1 if errs else 0

    check = argv[:1] == ['--check']
    failed, published, slugs = False, [], {}
    waiting = queue()
    if not waiting:
        print('No posts waiting in _scheduled/.')
    for path in waiting:
        name = os.path.relpath(path, SITE)
        try:
            meta, body = read_post(path)
            errs = validate(path, meta, body)
        except ValueError as e:
            meta, errs = {}, [str(e)]
        if meta.get('_slug') in slugs:
            errs.append(f'same slug as {slugs[meta["_slug"]]}')
        slugs[meta.get('_slug')] = name
        if errs:
            failed = True
            print(f'✗ {name}'); [print('   -', e) for e in errs]
            continue
        when = datetime.datetime.combine(meta['_date'], meta['_time'], TZ)
        due = when <= now
        print(f'✓ {name}: {meta["title"]} → /post/{meta["_slug"]}/ on {fmt_date(meta["_date"])} at {when:%-I:%M %p} Houston time' + (' (due)' if due else ''))
        if check or not due:
            continue
        page = build_page(meta, render_body(body))
        os.makedirs(os.path.join(SITE, 'post', meta['_slug']))
        open(os.path.join(SITE, 'post', meta['_slug'], 'index.html'), 'w', encoding='utf-8').write(page)
        add_to_blog_index(meta)
        add_to_sitemap(meta)
        os.makedirs(DONE, exist_ok=True)
        shutil.move(path, os.path.join(DONE, os.path.basename(path)))
        published.append(meta['title'])
    for t in published:
        print('published:', t)
    if os.environ.get('GITHUB_OUTPUT') and published:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write('published=' + '; '.join(published).replace('\n', ' ') + '\n')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
