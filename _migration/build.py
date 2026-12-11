#!/usr/bin/env python3
"""Build static blog/news pages from the Wix export.
usage: build.py SITE_DIR EXPORT_JSON IMAGE_MAP_JSON
IMAGE_MAP_JSON maps wix media base URL -> site path ("/images/blog/x.jpg"); may be {} to hotlink."""
import json, sys, re, html, os, datetime
from html.parser import HTMLParser

site, export_path, map_path = sys.argv[1:4]
data = json.load(open(export_path))
imap = json.load(open(map_path)) if os.path.exists(map_path) else {}
MISSING = set()
BROKEN = set(json.load(open('/home/user/tools/broken.json'))) if os.path.exists('/home/user/tools/broken.json') else set()
OLD = re.compile(r'^https?://(www\.)?tanjablandiniyourrealestateangel\.com', re.I)
BASE = 'https://www.tanjablandini.com'

tpl = open(os.path.join(site, 'blog-1/index.html'), encoding='utf-8').read()
HEAD_END = tpl.index('</head>')
BODY_START = tpl.index('<body>')
HERO = tpl.index('<section class="page-hero"')
MAIN_END = tpl.index('</main>') + len('</main>')
header_html = tpl[BODY_START:HERO]
footer_html = tpl[MAIN_END:]
head_common = re.search(r'(<link rel="icon".*?<link rel="stylesheet" href="/style.css">)', tpl, re.S).group(1)

ANGEL_RULES = [
    (r'Tanja Blandini of Your Real Estate Angel ', 'Tanja Blandini '),
    (r'Tanja Blandini, founder of Your Real Estate Angel,', 'Tanja Blandini'),
    (r'Tanja Blandini and Your Real Estate Angel focus', 'Tanja Blandini focuses'),
    (r'Tanja Blandini and Your Real Estate Angel specialize', 'Tanja Blandini specializes'),
    (r'Founded by Tanja Blandini, Your Real Estate Angel was', "Tanja Blandini's practice was"),
    (r'Your Real Estate Angel, founded by Tanja Blandini,', 'Tanja Blandini'),
    (r'Your Real Estate Angel is', "Tanja Blandini's practice is"),
    (r'([Cc]hoose|[Dd]oes|[Cc]an) Your Real Estate Angel', r'\1 Tanja Blandini'),
    (r'Your Real Estate Angel', 'Your Real Estate Agent'),
    (r'(?<!Blue )(?<!Los )Real Estate Angel', 'Real Estate Agent'),
]
def deangel(s):
    for a, b in ANGEL_RULES: s = re.sub(a, b, s or '')
    return s

def esc(s): return html.escape(s or '', quote=True)

def img_url(u):
    base = re.sub(r'(static\.wixstatic\.com/media/[^/?#]+).*', r'\1', u or '')
    if imap and 'wixstatic.com' in base:
        if base in imap: return imap[base]
        return '' if base in BROKEN else base   # BROKEN = already 403 on Wix
    return imap.get(base, base)

def fix_href(h):
    if OLD.match(h):
        p = OLD.sub('', h) or '/'
        if '/blog-1/hashtags/' in p or '/blog-1/categories/' in p:
            return '/blog-1/'
        if p.startswith('/news/'):
            from urllib.parse import unquote
            return '/news/' + clean_slug(unquote(p[6:].split('?')[0])).replace('your-real-estate-angel', 'tanja-blandini') + '/'
        if p.rstrip('/') == '/contact-your-real-estate-angel-houston':
            return '/contact/'
        loc_ = p.split('?')[0].split('#')[0].strip('/')
        from urllib.parse import unquote as _uq
        if loc_ and not loc_.startswith(('post/', 'news/')) and not os.path.exists(os.path.join(site, _uq(loc_), 'index.html')):
            MISSING.add(p); return h   # page not on new site yet: keep the Wix link
        return p
    return h

class Clean(HTMLParser):
    """Re-emit the already-sanitized body, rewriting links and images."""
    def __init__(self):
        super().__init__(convert_charrefs=False); self.out = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'img':
            src = img_url(a.get('src', ''))
            if not src: return
            self.out.append(f'<img src="{esc(src)}" alt="{esc(a.get("alt",""))}" loading="lazy">'); return
        if tag == 'iframe':
            src = a.get('src', '')
            if src: self.out.append(f'<div class="video"><iframe src="{esc(src)}" loading="lazy" allowfullscreen></iframe></div>')
            return
        if tag == 'a':
            h = fix_href(a.get('href', ''))
            ext = h.startswith('http') and 'tanjablandini.com' not in h
            self.out.append(f'<a href="{esc(h)}"' + (' rel="noopener" target="_blank"' if ext else '') + '>'); return
        if tag == 'br': self.out.append('<br>'); return
        self.out.append(f'<{tag}>')
    def handle_endtag(self, tag):
        if tag in ('img', 'iframe', 'br'): return
        self.out.append(f'</{tag}>')
    def handle_data(self, d): self.out.append(d)
    def handle_entityref(self, n): self.out.append(f'&{n};')
    def handle_charref(self, n): self.out.append(f'&#{n};')

def clean_body(b, cover=None):
    p = Clean(); p.feed(b); s = ''.join(p.out)
    # drop a leading image identical to the cover (shown separately)
    if cover:
        s = re.sub(r'^\s*<img src="' + re.escape(cover) + r'"[^>]*>\s*(<br>\s*)*', '', s)
    s = re.sub(r'(<br>\s*){2,}', '<br>', s)
    s = re.sub(r'</(p|h\d|ul|ol|blockquote|table)>\s*<br>', r'</\1>', s)
    s = re.sub(r'<(strong|em|u)>\s*</\1>', '', s)
    s = re.sub(r'<p>\s*</p>', '', s)
    return s.strip()

def ricos(nodes):
    out = []
    def text(n):
        t = esc(n.get('textData', {}).get('text', ''))
        for d in n.get('textData', {}).get('decorations', []):
            if d['type'] == 'BOLD': t = f'<strong>{t}</strong>'
            elif d['type'] == 'ITALIC': t = f'<em>{t}</em>'
            elif d['type'] == 'LINK':
                u = fix_href(d.get('linkData', {}).get('link', {}).get('url', ''))
                if u: t = f'<a href="{esc(u)}">{t}</a>'
        return t
    def inline(n): return ''.join(text(c) if c['type'] == 'TEXT' else inline(c) for c in n.get('nodes', []))
    def block(n):
        t = n['type']
        if t == 'PARAGRAPH':
            s = inline(n); return f'<p>{s}</p>' if s.strip() else ''
        if t == 'HEADING':
            l = min(max(n.get('headingData', {}).get('level', 2), 2), 4)
            return f'<h{l}>{inline(n)}</h{l}>'
        if t in ('BULLETED_LIST', 'ORDERED_LIST'):
            tag = 'ul' if t == 'BULLETED_LIST' else 'ol'
            return f'<{tag}>' + ''.join(block(c) for c in n['nodes']) + f'</{tag}>'
        if t == 'LIST_ITEM':
            inner = ''.join(block(c) for c in n['nodes'])
            inner = re.sub(r'^<p>(.*)</p>$', r'\1', inner, flags=re.S)
            return f'<li>{inner}</li>'
        if t == 'BLOCKQUOTE': return '<blockquote>' + ''.join(block(c) for c in n['nodes']) + '</blockquote>'
        if t == 'DIVIDER': return '<hr>'
        return inline(n)
    return ''.join(block(n) for n in nodes)

def strip_tags(s): return html.unescape(re.sub(r'<[^>]+>', '', s or '')).replace('​', '').strip()

def fmt_date(iso):
    d = datetime.date.fromisoformat(iso[:10]); return d.strftime('%B %-d, %Y')

def page(path, title, desc, h1, eyebrow, crumbs, inner, og_image, jsonld, og_type='article'):
    url = f'{BASE}/{path}/'
    head = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Tanja Blandini</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)} | Tanja Blandini">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{esc(og_image if og_image.startswith('http') else BASE + og_image)}">
<meta name="twitter:card" content="summary_large_image">
{head_common}
''' + ''.join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>\n' for j in jsonld) + '</head>\n'
    hero = f'''<section class="page-hero" style="background-image:url('/images/interior.jpg')"><div class="wrap narrow">
<div class="eyebrow">{eyebrow}</div>
<h1>{esc(h1)}</h1></div></section>
'''
    crumb = '<div class="breadcrumb">' + ' / '.join(f'<a href="{u}">{esc(n)}</a>' for n, u in crumbs) + '</div>'
    cta = '<section class="cta"><h2>Ready to talk about your next move?</h2><p>Tanja works in Italian, Spanish and English. Book a free, no-pressure consultation.</p><a class="btn" href="/contact/">Book your free consultation</a></section>'
    doc = head + header_html + hero + f'<main class="article"><div class="narrow">{crumb}\n{inner}\n{cta}</div></main>' + footer_html
    d = os.path.join(site, path); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(doc)

def breadcrumb_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(items)]}

author = {"@type": "Person", "name": "Tanja Blandini", "url": BASE + "/about-tanja-blandini/"}
import subprocess
existing = set(subprocess.run(['git', '-C', site, 'ls-tree', '--name-only', 'f83d228', 'post/'], capture_output=True, text=True).stdout.split())
existing = {e.split('/', 1)[1] for e in existing}
built_posts, built_news, skipped = [], [], []

for p in data['posts']:
    slug = p['slug']
    if slug in existing:
        skipped.append(slug); continue
    cover = img_url(p['image']) if p.get('image') else ''
    p['title'] = deangel(p['title']); p['description'] = deangel(p.get('description', ''))
    body = deangel(clean_body(p['body'], cover)).replace('https://www.tanjablandiniyourrealestateangel.com', 'https://www.tanjablandini.com')
    date = p.get('datePublished') or p.get('lastmod')
    desc = (p.get('description') or '').strip()
    if not desc or not desc[0].isupper():
        first = next((strip_tags(m) for m in re.findall(r'<p>(.*?)</p>', body, re.S) if len(strip_tags(m)) > 40), strip_tags(body))
        desc = first
    if len(desc) > 160: desc = desc[:157].rsplit(' ', 1)[0] + '…'
    inner = (f'<p class="post-meta">By Tanja Blandini · <time datetime="{date[:10]}">{fmt_date(date)}</time></p>'
             + (f'<img class="post-cover" src="{esc(cover)}" alt="{esc(p["title"])}">' if cover else '')
             + f'<div class="post-body">{body}</div>')
    ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": p['title'], "datePublished": date,
           "dateModified": p.get('dateModified') or date, "author": author, "description": desc,
           "image": (BASE + cover) if cover.startswith('/') else cover, "mainEntityOfPage": f"{BASE}/post/{slug}/"},
          breadcrumb_ld([("Home", "/"), ("Blog", "/blog-1/"), (p['title'], f"/post/{slug}/")])]
    page(f'post/{slug}', p['title'], desc, p['title'], 'Blog', [("Home", "/"), ("Blog", "/blog-1/")], inner, cover or '/images/hero.jpg', ld)
    built_posts.append({"slug": slug, "title": p['title'], "date": date[:10], "desc": desc, "cover": cover})

def clean_slug(s):
    s = re.sub(r"[’'‘]", '', s.lower())
    s = re.sub(r'[^a-z0-9\u00c0-\u024f-]+', '-', s)
    return re.sub(r'-{2,}', '-', s).strip('-')

redirects = []
for n in data['news']:
    slug = clean_slug(n['slug'])
    redirects.append(('/news/' + n['url'].split('/news/')[1], f'{BASE}/news/{slug}/'))
    slug = slug.replace('your-real-estate-angel', 'tanja-blandini')
    redirects[-1] = (redirects[-1][0], f'{BASE}/news/{slug}/')
    texts = [deangel(strip_tags(h)) for h in n['htmls']]
    texts = [t for t in texts if t]
    title = texts[0] if texts else n['seoTitle'].split(' | ')[0]
    date_txt = next((t for t in texts if re.fullmatch(r'[A-Z][a-z]{2} \d{1,2}, \d{4}', t)), None)
    date = datetime.datetime.strptime(date_txt, '%b %d, %Y').date().isoformat() if date_txt else n['lastmod'][:10]
    summary = next((t for t in texts[1:] if t != date_txt and len(t) > 40), '')
    body = deangel(''.join(ricos(r['nodes']) for r in n['rich']))
    desc = (n.get('description') or summary or strip_tags(body))[:300]
    if len(desc) > 160: desc = desc[:157].rsplit(' ', 1)[0] + '…'
    inner = (f'<p class="post-meta">By Tanja Blandini · <time datetime="{date}">{fmt_date(date)}</time></p>'
             f'<div class="post-body">{body}</div>')
    ld = [{"@context": "https://schema.org", "@type": "NewsArticle", "headline": title, "datePublished": date,
           "author": author, "description": desc, "mainEntityOfPage": f"{BASE}/news/{slug}/"},
          breadcrumb_ld([("Home", "/"), ("News", "/news/"), (title, f"/news/{slug}/")])]
    page(f'news/{slug}', title, desc, title, 'News &amp; Insights', [("Home", "/"), ("News", "/news/")], inner, '/images/hero.jpg', ld)
    built_news.append({"slug": slug, "title": title, "date": date, "desc": desc})

for p in data['posts']:
    redirects.append(('/post/' + p['url'].split('/post/')[1], f"{BASE}/post/{p['slug']}/"))
redirects += [('/blog-1', BASE + '/blog-1/'), ('/news', BASE + '/news/')]
import csv
with open('/home/user/tools/wix-redirects.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Old URL', 'New URL'])
    for a, b in redirects: w.writerow([a, b])
json.dump({"posts": built_posts, "news": built_news, "skipped": skipped}, open('/home/user/tools/built.json', 'w'), indent=1)
print('pages still on Wix:', sorted(MISSING))
print(len(built_posts), 'posts,', len(built_news), 'news, skipped', skipped)

# ---------- index pages ----------
def kami_post(slug):
    s = open(os.path.join(site, 'post', slug, 'index.html'), encoding='utf-8').read()
    t = re.search(r'<h1>(.*?)</h1>', s).group(1)
    d = re.search(r'<meta name="description" content="([^"]*)"', s).group(1)
    c = re.search(r'class="post-cover" src="([^"]+)"', s)
    return html.unescape(t), html.unescape(d), c.group(1) if c else ''

src_dates = {p['slug']: (p.get('datePublished') or p['lastmod'])[:10] for p in data['posts']}
allposts = list(built_posts)
for slug in skipped:
    t, d, c = kami_post(slug)
    allposts.append({"slug": slug, "title": t, "date": src_dates.get(slug, '2026-12-01'), "desc": d, "cover": c})
allposts.sort(key=lambda x: x['date'], reverse=True)

def listing(items, prefix, with_img):
    out, year = [], None
    for it in items:
        y = it['date'][:4]
        if y != year:
            if year: out.append('</div>')
            out.append(f'<h2 id="y{y}">{y}</h2><div class="post-list">'); year = y
        img = f'<img src="{esc(it["cover"])}" alt="" loading="lazy">' if with_img and it.get('cover') else ''
        out.append(f'<a class="post-item" href="/{prefix}/{esc(it["slug"])}/">{img}<div><time datetime="{it["date"]}">{fmt_date(it["date"])}</time>'
                   f'<h3>{esc(it["title"])}</h3><p>{esc(it["desc"][:180])}</p></div></a>')
    out.append('</div>')
    return ''.join(out)

years = sorted({p['date'][:4] for p in allposts}, reverse=True)
blog_inner = ('<p class="answer">Tanja\'s articles on Katy and Houston neighborhoods, buying, selling, new construction and life transitions. '
              f'{len(allposts)} articles, newest first. Looking for short market answers? See <a href="/news/">News &amp; Insights</a>.</p>'
              '<p class="year-jump">Jump to: ' + ' · '.join(f'<a href="#y{y}">{y}</a>' for y in years) + '</p>'
              + listing(allposts, 'post', True))
page('blog-1', 'Katy & Houston Real Estate Blog', 'Guides and articles on Katy neighborhoods, buying, selling and life transitions from Tanja Blandini.',
     'Real estate guides and articles', 'Tanja Blandini · Blog', [("Home", "/")], blog_inner, '/images/hero.jpg',
     [breadcrumb_ld([("Home", "/"), ("Blog", "/blog-1/")])], og_type='website')

built_news.sort(key=lambda x: x['date'], reverse=True)
news_inner = (f'<p class="answer">Short answers to the questions buyers and sellers ask about Katy, Fulshear, Cinco Ranch and Houston. {len(built_news)} articles, newest first.</p>'
              + listing(built_news, 'news', False))
page('news', 'Real Estate News & Insights', 'Short answers on buying, selling and choosing a Realtor in Katy, Fulshear, Cinco Ranch and Houston from Tanja Blandini.',
     'News &amp; insights'.replace('&amp;', '&'), 'Tanja Blandini · News', [("Home", "/")], news_inner, '/images/hero.jpg',
     [breadcrumb_ld([("Home", "/"), ("News", "/news/")])], og_type='website')

# ---------- sitemap ----------
sm_path = os.path.join(site, 'sitemap.xml')
sm = open(sm_path, encoding='utf-8').read()
have = set(re.findall(r'<loc>([^<]+)</loc>', sm))
from urllib.parse import quote
add = []
def loc(path): return BASE + '/' + quote(path) + '/'
for p in built_posts:
    if loc('post/' + p['slug']) not in have: add.append((loc('post/' + p['slug']), p['date']))
if loc('news') not in have: add.append((loc('news'), datetime.date.today().isoformat()))
for n in built_news:
    if loc('news/' + n['slug']) not in have: add.append((loc('news/' + n['slug']), n['date']))
sm = sm.replace('</urlset>', ''.join(f'  <url><loc>{esc(u)}</loc><lastmod>{d}</lastmod></url>\n' for u, d in add) + '</urlset>')
open(sm_path, 'w', encoding='utf-8').write(sm)
print('sitemap +', len(add))
