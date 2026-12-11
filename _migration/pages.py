#!/usr/bin/env python3
"""Static versions of the 4 Wix pages that blog posts link to."""
import sys, os, re, json, html
site = sys.argv[1]
tpl = open(os.path.join(site, 'blog-1/index.html'), encoding='utf-8').read()
header = tpl[tpl.index('<body>'):tpl.index('<section class="page-hero"')]
footer = tpl[tpl.index('</main>') + 7:]
head_common = re.search(r'(<link rel="icon".*?<link rel="stylesheet" href="/style.css">)', tpl, re.S).group(1)
BASE = 'https://www.tanjablandini.com'
CTA = '<section class="cta"><h2>Ready to talk about your next move?</h2><p>Tanja works in Italian, Spanish and English. Book a free, no-pressure consultation.</p><a class="btn" href="/contact/">Book your free consultation</a></section>'
e = lambda s: html.escape(s, quote=True)

def page(slug, title, desc, h1, inner):
    url = f'{BASE}/{slug}/'
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + '/'},
        {"@type": "ListItem", "position": 2, "name": h1, "item": url}]}
    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | Tanja Blandini</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)} | Tanja Blandini">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/images/hero.jpg">
<meta name="twitter:card" content="summary_large_image">
{head_common}
<script type="application/ld+json">{json.dumps(bc)}</script>
</head>
''' + header + f'''<section class="page-hero" style="background-image:url('/images/interior.jpg')"><div class="wrap narrow">
<div class="eyebrow">Tanja Blandini · Resources</div>
<h1>{e(h1)}</h1></div></section>
<main class="article"><div class="narrow"><div class="breadcrumb"><a href="/">Home</a> / <a href="/resources/">Resources</a></div>
{inner}
{CTA}</div></main>''' + footer
    os.makedirs(os.path.join(site, slug), exist_ok=True)
    open(os.path.join(site, slug, 'index.html'), 'w', encoding='utf-8').write(doc)

files = [("Divorce selling guide", "/files/divorce-selling-guide.pdf", "PDF"),
         ("Facts about selling during a divorce", "/files/facts-in-divorce-selling.pdf", "PDF"),
         ("Things to do before selling", "/files/things-to-do-before-selling.pdf", "PDF"),
         ("Seller's net sheet calculator", "https://seller-net-sheet-calculator.lovable.app/", "Online tool"),
         ("Homebuyer mistakes to avoid", "/files/homebuyer-mistakes.pdf", "PDF"),
         ("Real estate dictionary", "/files/real-estate-dictionary.pdf", "PDF"),
         ("Property analysis spreadsheet", "/files/property-analysis-spreadsheet.xlsx", "Excel"),
         ("Retirement roadmap", "/files/retirement-roadmap.pdf", "PDF"),
         ("Become debt-free", "/files/become-debt-free.pdf", "PDF")]
items = ''.join(f'<li><a href="{u}"' + (' rel="noopener" target="_blank"' if u.startswith('http') else ' download') + f'>{e(n)}</a> <span class="note">({k})</span></li>' for n, u, k in files)
page('resources', 'Free Real Estate Resources', 'Free guides, checklists and calculators for buying, selling and moving in Katy and Houston from Tanja Blandini.',
     'Free real estate resources',
     '<p class="answer">Free guides, checklists and calculators for buying, selling, renting and moving in Katy and Houston.</p>'
     '<p>Whether you are buying your first home, investing, or getting ready to sell, these materials give you a head start. They are free to download.</p>'
     f'<h2>Guides and tools</h2><ul>{items}</ul>'
     '<h2>Calculators and maps</h2><ul><li><a href="/monthly-affordability/">Monthly payment and affordability calculators</a></li>'
     '<li><a href="/houstonroadmaps/">Houston live traffic map</a></li><li><a href="/houston-community-land-trust/">Harris County Community Land Trust</a></li></ul>'
     '<p>Have a suggestion for a new resource? <a href="/contact/">Let Tanja know</a>.</p>')

page('monthly-affordability', 'Real Estate Calculators', 'Estimate your monthly payment and buying power with free mortgage calculators. Always consult your lender to get qualified.',
     'Monthly payment and affordability calculators',
     '<p class="answer">Estimate your monthly payment and buying power. Always consult your lender to get qualified.</p>'
     '<h2>Affordability calculator</h2><div class="calc"><iframe src="https://alamoagent.com/calc/TlRnek5UQT1AODkxMjdAc2hhcmVkQDEuMw==" title="Affordability calculator" loading="lazy"></iframe></div>'
     '<h2>Monthly payment calculator</h2><div class="calc"><iframe src="https://alamoagent.com/calc/TlRnek5UQT1AODkxMzJAc2hhcmVkQDEuMw==" title="Monthly payment calculator" loading="lazy"></iframe></div>'
     '<p class="note">Results are estimates only and are not a loan offer or approval.</p>')

page('houstonroadmaps', 'Houston Road Maps and Live Traffic', 'Live Houston traffic, incidents and road closures from Houston TranStar, for planning commutes from Katy and Cinco Ranch.',
     'Houston live traffic map',
     '<p class="answer">Live traffic, incidents and road closures across Greater Houston from Houston TranStar. Useful for checking a commute before you choose a neighborhood.</p>'
     '<div class="calc map"><iframe src="https://traffic.houstontranstar.org/layers/layers_ve.aspx?&inc=true&rc=true&lc=true&rfw=true" title="Houston TranStar traffic map" loading="lazy"></iframe></div>'
     '<p>Planning a move? Read <a href="/commuting-from-katy/">commuting from Katy</a>.</p>')

page('houston-community-land-trust', 'Houston Community Land Trust', "The Homebuyer Choice Program provides financial assistance grants to eligible homebuyers in Houston's rising housing market.",
     'Harris County Community Land Trust',
     "<p class=\"answer\">The Homebuyer Choice Program is a partnership between the Houston Community Land Trust and homebuyers who are often priced out of quality homeownership opportunities in Houston's rising housing market. The program provides financial assistance grants to eligible homebuyers, making the purchase price of a home affordable.</p>"
     '<p>Read more in <a href="/post/helping-families-achieve-affordable-homeownership-harris-county-community-land-trust/">Helping families achieve affordable homeownership with the Harris County Community Land Trust</a>.</p>'
     '<p>Want to know if you qualify? <a href="/contact/">Contact Tanja</a> or call <a href="tel:+18326594535">(832) 659-4535</a>.</p>')
print('ok')
