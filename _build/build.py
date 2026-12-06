#!/usr/bin/env python3
"""Build the Hoyas Across America website from _build/src-index.html.

Usage: python3 build.py [src-index.html] [out-dir]
Env:   HAA_DOMAIN (default hoyasacrossamerica.com)

_build/src-index.html in this repo is the single source of truth (since Dec 5,
2026; the claude.ai artifact is now only a pointer to the domain). Every map
update is made there, then this script regenerates the public site (home page plus one crawlable
page per state, sitemap, robots) and the output folder is deployed.
"""
import html, json, os, re, shutil, sys, datetime

SRC = sys.argv[1] if len(sys.argv) > 1 else "src-index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "site"
DOMAIN = os.environ.get("HAA_DOMAIN", "hoyasacrossamerica.com")
BASE = f"https://{DOMAIN}"
FB = "https://www.facebook.com/HoyasAcrossAmerica"
EMAIL = "hoyasacrossamerica@gmail.com"

FIPS = {"01":"Alabama","02":"Alaska","04":"Arizona","05":"Arkansas","06":"California","08":"Colorado","09":"Connecticut","10":"Delaware","11":"District of Columbia","12":"Florida","13":"Georgia","15":"Hawaii","16":"Idaho","17":"Illinois","18":"Indiana","19":"Iowa","20":"Kansas","21":"Kentucky","22":"Louisiana","23":"Maine","24":"Maryland","25":"Massachusetts","26":"Michigan","27":"Minnesota","28":"Mississippi","29":"Missouri","30":"Montana","31":"Nebraska","32":"Nevada","33":"New Hampshire","34":"New Jersey","35":"New Mexico","36":"New York","37":"North Carolina","38":"North Dakota","39":"Ohio","40":"Oklahoma","41":"Oregon","42":"Pennsylvania","44":"Rhode Island","45":"South Carolina","46":"South Dakota","47":"Tennessee","48":"Texas","49":"Utah","50":"Vermont","51":"Virginia","53":"Washington","54":"West Virginia","55":"Wisconsin","56":"Wyoming"}

e = lambda s: html.escape(str(s or ""), quote=True)
slug = lambda s: re.sub(r"[^a-z]+", "-", s.lower())

def fmt_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"

src = open(SRC, encoding="utf-8").read()
data = json.loads(re.search(r'<script id="haa-data" type="application/json">(.*?)</script>', src, re.S).group(1))

# States on the map, in the order they joined (first grower's date).
states = []
for fips, r in data["states"].items():
    if not (r and r.get("revealed")):
        continue
    growers = [r] + data.get("extra_growers", {}).get(fips, [])
    states.append({"fips": fips, "name": FIPS[fips], "slug": slug(FIPS[fips]), "growers": growers, "joined": r.get("joined", "")})
states.sort(key=lambda s: s["joined"])
_used = set()
for _s in states:
    for _g in _s["growers"]:
        base = slug(_g["grower"]).strip("-")
        gs = base if base not in _used else f'{base}-{_s["slug"]}'
        _used.add(gs)
        _g["_slug"] = gs
        _g["_state"] = _s["name"]
        _g["_state_slug"] = _s["slug"]
n_states = len(states)
n_growers = sum(len(s["growers"]) for s in states)
n_committed = len(data.get("committed_list", []))
updated = data.get("published_at", "")[:10]

DESC = (f"Hoyas Across America is a hoya collection growing together in Draper, Utah, one state at a time. "
        f"{n_growers} growers from {n_states} states have each contributed a hoya they chose, credited by name with photos and their own words.")

# Base for the site's own JSON-LD, shared by every page.
ORG = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "Hoyas Across America",
    "url": BASE + "/",
    "logo": BASE + "/img/hero.jpg",
    "email": EMAIL,
    "description": DESC,
    "founder": {"@type": "Person", "name": "Melissa L. Brown", "address": {"@type": "PostalAddress", "addressLocality": "Draper", "addressRegion": "UT", "addressCountry": "US"}},
    "location": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": "Draper", "addressRegion": "UT", "addressCountry": "US"}},
    "sameAs": [FB],
}

FAVICON = ('<link rel="icon" href="data:image/svg+xml,'
           '%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 32 32%22%3E'
           '%3Ccircle cx=%2216%22 cy=%2216%22 r=%2216%22 fill=%22%23386C6B%22/%3E'
           '%3Cpath d=%22M16 6l3 7 7 3-7 3-3 7-3-7-7-3 7-3z%22 fill=%22%23F7F7F3%22/%3E%3C/svg%3E">')

def head_meta(title, desc, path, image="/img/hero.jpg", extra_ld=None):
    url = BASE + path
    lds = [ORG] + ([extra_ld] if extra_ld else [])
    ld = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds)
    return (f'<meta name="description" content="{e(desc)}">'
            f'<link rel="canonical" href="{e(url)}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="Hoyas Across America">'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(BASE + image)}">'
            f'<meta name="twitter:card" content="summary_large_image">'
            f'{FAVICON}{ld}')

# ---------- Home page ----------
home = re.sub(r"<!--moved-banner-->.*?<!--/moved-banner-->\n?", "", src, flags=re.S)
home = home.replace('<meta name="claude:viewport-fit-sides" content="cover">', "")
home = home.replace("<html>", '<html lang="en">', 1)
home = home.replace('<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>', '<script src="/js/d3.min.js"></script>')
home = home.replace('<script src="https://cdnjs.cloudflare.com/ajax/libs/topojson/3.0.2/topojson.min.js"></script>', '<script src="/js/topojson-client.min.js"></script>')
assert "cdnjs" not in home, "CDN script tags not replaced"
home = home.replace("<title>Hoyas Across America</title>",
                    "<title>Hoyas Across America: a hoya collection from growers in every state</title>"
                    + head_meta("Hoyas Across America", DESC, "/"), 1)

state_links = " · ".join(f'<a href="/states/{s["slug"]}/">{e(s["name"])}</a>' for s in states)
static_block = (
    '<section class="about" id="states-index">'
    '<h2>States on the Map</h2>'
    f'<p>{n_growers} growers in {n_states} states so far, with {n_committed} more committed. Each state has its own page with every grower, their plant and their photos.</p>'
    f'<p>{state_links}</p>'
    '<p>Growers: ' + " · ".join(f'<a href="/growers/{g["_slug"]}/">{e(g["grower"])}</a>' for g in sorted((g for s in states for g in s["growers"]), key=lambda g: g.get("joined") or "9999")) + '</p>'
    '</section>\n  <footer>'
)
home = home.replace("<footer>", static_block, 1)
home = home.replace('<div>State geometry:', f'<div>Hoyas Across America · Draper, Utah · <a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="{FB}" target="_blank" rel="noopener">Facebook</a></div>\n    <div>State geometry:', 1)

# ---------- State pages ----------
PAGE_CSS = """
:root{--bg:#F7F7F3;--ink:#213A3A;--ink-soft:#4F6463;--line:#386C6B;--plum:#814150;--panel-line:#D6DEDC;
--display:"Fraunces",Georgia,serif;--body:"Alegreya Sans","Gill Sans","Segoe UI",sans-serif;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#132020;--ink:#ECF1EF;--ink-soft:#A9BDBA;--line:#8FB5B2;--plum:#C4788B;--panel-line:#2E4241;color-scheme:dark}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.55 var(--body)}
.wrap{max-width:760px;margin:0 auto;padding:16px 18px 48px}
a{color:var(--line)}
.top{display:flex;align-items:center;gap:12px;border-bottom:1px solid var(--panel-line);padding-bottom:10px;margin-bottom:18px}
.top img{width:120px;height:auto;display:block}
.top nav{font-size:15px;margin-left:auto;text-align:right}
h1{font:800 clamp(28px,6vw,42px)/1.1 var(--display);margin:8px 0 6px}
h2{font:800 26px/1.2 var(--display);margin:0 0 2px}
h3{font-size:15px;letter-spacing:.06em;text-transform:uppercase;color:var(--plum);margin:22px 0 6px}
.lede{color:var(--ink-soft)}
article{border-top:1px solid var(--panel-line);padding-top:22px;margin-top:26px}
.biz{font-weight:700;margin:0}.credit{font-size:15px;color:var(--ink-soft)}
.plant{font-style:italic;font-weight:500}
.photos{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.photos figure{margin:0}.photos img{width:100%;aspect-ratio:4/5;object-fit:cover;display:block}
.photos figcaption{font-size:13px;margin-top:4px;font-style:italic}
.photos figcaption span{font-style:normal;color:var(--ink-soft);display:block}
.cta{margin-top:30px;padding:14px 16px;border:1px solid var(--panel-line);background:rgba(56,108,107,.06)}
footer{margin-top:32px;border-top:1px solid var(--panel-line);padding-top:12px;font-size:14px;color:var(--ink-soft)}
"""

def grower_article(r, state_name, own_page=False):
    head = e(r["grower"]) if own_page else f'<a href="/growers/{r["_slug"]}/">{e(r["grower"])}</a>'
    out = ['<article>', f'<h2>{head}</h2>']
    if r.get("business"):
        out.append(f'<p class="biz">{e(r["business"])}</p>')
    links = r.get("links") or ([{"label": r.get("site_name") or r["site_url"], "url": r["site_url"]}] if r.get("site_url") else [])
    line = [f'<a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}</a>' for l in links] + [e(r.get("location"))]
    out.append(f'<p class="credit">{" · ".join(line)}</p>')
    if r.get("plants"):
        figs = []
        for pl in r["plants"]:
            img = (f'<img src="/{e(pl["photo"])}" alt="{e(pl["name"])}" loading="lazy">' if pl.get("photo")
                   else '<div class="credit">Photo coming soon</div>')
            cap = e(pl["name"]) + (f'<span>{e(pl["photo_credit"])}</span>' if pl.get("photo_credit") else "")
            figs.append(f'<figure>{img}<figcaption>{cap}</figcaption></figure>')
        out.append('<h3>Photographs</h3><div class="photos">' + "".join(figs) + '</div>')
    if r.get("photo_note"):
        out.append(f'<p class="credit">{e(r["photo_note"])}</p>')
    out.append(f'<h3>Contribution</h3><p><span class="plant">{e(r.get("plant"))}</span>'
               + (f' <span class="credit">({e(r["plant_note"])})</span>' if r.get("plant_note") else "") + '</p>')
    if r.get("about"):
        out.append('<h3>About the plants</h3>' + "".join(f'<p>{e(p)}</p>' for p in str(r["about"]).split("\n\n")))
    if r.get("story"):
        out.append(f'<h3>In the grower\'s words</h3><p>{e(r["story"])}</p>' + (f'<p>{e(r["story_after"])}</p>' if r.get("story_after") else ""))
    if r.get("about_links"):
        out.append('<h3>Further reading</h3><p class="credit">' + " · ".join(
            f'<a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}</a>' for l in r["about_links"]) + '</p>')
    if r.get("joined"):
        out.append(f'<p class="credit">Joined the collection {fmt_date(r["joined"])}{", " + e(r["joined_note"]) if r.get("joined_note") else ""}.</p>')
    if r.get("credit"):
        out.append(f'<p class="credit">{e(r["credit"])}</p>')
    out.append('</article>')
    return "\n".join(out)

def state_page(s):
    names = [g["grower"] for g in s["growers"]]
    plants = [g.get("plant", "") for g in s["growers"]]
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    title = f"{s['name']} | Hoyas Across America"
    desc = f"{s['name']} in Hoyas Across America: {who} contributed {'; '.join(plants)} to a hoya collection growing together in Draper, Utah."
    first_photo = (s["growers"][0].get("share_photo") if s["growers"] else None) or next((p["photo"] for g in s["growers"] for p in g.get("plants", []) if p.get("photo")), "img/hero.jpg")
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Hoyas Across America", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": s["name"], "item": f'{BASE}/states/{s["slug"]}/'}]}
    count = "grower" if len(names) == 1 else "growers"
    WORDS = ["Zero","One","Two","Three","Four","Five","Six","Seven","Eight","Nine","Ten","Eleven","Twelve"]
    n_word = WORDS[len(names)] if len(names) < len(WORDS) else str(len(names))
    body = "\n".join(grower_article(g, s["name"]) for g in s["growers"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
{head_meta(title, desc, f'/states/{s["slug"]}/', '/' + first_photo, crumbs)}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,800&family=Alegreya+Sans:ital,wght@0,400;0,500;0,700;1,400&display=swap">
<style>{PAGE_CSS}</style></head><body><div class="wrap">
<header class="top"><a href="/"><img src="/img/hero.jpg" width="1536" height="1024" alt="Hoyas Across America"></a>
<nav><a href="/#{s['slug']}">{e(s['name'])} on the map</a><br><a href="/">All states</a></nav></header>
<main>
<h1>{e(s['name'])}</h1>
<p class="lede">{n_word} {count} from {e(s['name'])} {'has' if len(names)==1 else 'have'} contributed to Hoyas Across America, a collection of hoyas from growers in every state, growing together in Draper, Utah. Each grower chose the plant they sent.</p>
{body}
<div class="cta"><strong>Grow hoyas in {e(s['name'])} or anywhere else?</strong> States can have more than one grower. Write to <a href="mailto:{EMAIL}">{EMAIL}</a>. Follow along on <a href="{FB}" target="_blank" rel="noopener">Facebook</a>.</div>
</main>
<footer>Hoyas Across America · Melissa L. Brown, Draper, Utah · <a href="/">Back to the map</a></footer>
</div></body></html>"""

def grower_page(g):
    title = f'{g["grower"]}, {g["_state"]} | Hoyas Across America'
    biz = f' of {g["business"]}' if g.get("business") else ""
    desc = f'{g["grower"]}{biz} ({g.get("location","")}) contributed {g.get("plant","")} to Hoyas Across America, a hoya collection from growers in every state, growing together in Draper, Utah.'
    photo = g.get("share_photo") or next((p["photo"] for p in g.get("plants", []) if p.get("photo")), "img/hero.jpg")
    url = f'{BASE}/growers/{g["_slug"]}/'
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Hoyas Across America", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": g["_state"], "item": f'{BASE}/states/{g["_state_slug"]}/'},
        {"@type": "ListItem", "position": 3, "name": g["grower"], "item": url}]}
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
{head_meta(title, desc, f'/growers/{g["_slug"]}/', '/' + photo, crumbs)}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,800&family=Alegreya+Sans:ital,wght@0,400;0,500;0,700;1,400&display=swap">
<style>{PAGE_CSS}</style></head><body><div class="wrap">
<header class="top"><a href="/"><img src="/img/hero.jpg" width="1536" height="1024" alt="Hoyas Across America"></a>
<nav><a href="/states/{g['_state_slug']}/">All {e(g['_state'])} growers</a><br><a href="/#{g['_state_slug']}">{e(g['_state'])} on the map</a></nav></header>
<main>
<p class="credit" style="text-transform:uppercase;letter-spacing:.06em;margin:0">{e(g['_state'])} · Hoyas Across America</p>
{grower_article(g, g['_state'], own_page=True).replace('<article>', '<article style="border-top:0;margin-top:6px;padding-top:0">', 1)}
<div class="cta"><strong>Hoyas Across America</strong> brings together hoyas from growers in every state, growing as one collection in Draper, Utah. <a href="/">See the map</a>. Grow hoyas yourself? Write to <a href="mailto:{EMAIL}">{EMAIL}</a>.</div>
</main>
<footer>Hoyas Across America · Melissa L. Brown, Draper, Utah · <a href="/">Back to the map</a></footer>
</div></body></html>"""

# ---------- Write output ----------
if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
# Photos: same pixels, scaled down for phones (long side 1400 px) and recompressed. No other change.
from PIL import Image
os.makedirs(os.path.join(OUT, "img"))
for fn in sorted(os.listdir("img")):
    src_p, dst_p = os.path.join("img", fn), os.path.join(OUT, "img", fn)
    im = Image.open(src_p)
    if max(im.size) > 1400:
        im.thumbnail((1400, 1400), Image.LANCZOS)
    im.convert("RGB").save(dst_p, "JPEG", quality=82, optimize=True, progressive=True)
    if os.path.getsize(dst_p) > os.path.getsize(src_p):
        shutil.copy(src_p, dst_p)
shutil.copytree("js", os.path.join(OUT, "js"))
shutil.copy("states-10m.json", os.path.join(OUT, "states-10m.json"))
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(home)
for s in states:
    d = os.path.join(OUT, "states", s["slug"])
    os.makedirs(d)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(state_page(s))
    for g in s["growers"]:
        gd = os.path.join(OUT, "growers", g["_slug"])
        os.makedirs(gd)
        open(os.path.join(gd, "index.html"), "w", encoding="utf-8").write(grower_page(g))

urls = [("/", updated)] + [(f'/states/{s["slug"]}/', max(g.get("joined", "") for g in s["growers"])) for s in states] + [(f'/growers/{g["_slug"]}/', g.get("joined", updated)) for s in states for g in s["growers"]]
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
    f"  <url><loc>{BASE}{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n"
open(os.path.join(OUT, "sitemap.xml"), "w").write(sm)
open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
open(os.path.join(OUT, "404.html"), "w").write(
    f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    f'<title>Not found | Hoyas Across America</title><body style="font:18px/1.5 sans-serif;max-width:640px;margin:40px auto;padding:0 18px">'
    f'<h1>That page isn\'t here.</h1><p><a href="/">Go to the Hoyas Across America map</a></p></body></html>')
open(os.path.join(OUT, "CNAME"), "w").write(DOMAIN + "\n")

# Private visitor counts (GoatCounter, approved by Melissa Dec 1, 2026). Dashboard: hoyasacrossamerica.goatcounter.com
GOATCOUNTER = '<script data-goatcounter="https://hoyasacrossamerica.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'
for root, _, files in os.walk(OUT):
    for fn in files:
        if fn.endswith(".html"):
            p = os.path.join(root, fn)
            html = open(p, encoding="utf-8").read()
            if "data-goatcounter" not in html:
                html = html.replace("</body>", GOATCOUNTER + "</body>", 1) if "</body>" in html else html + GOATCOUNTER
                open(p, "w", encoding="utf-8").write(html)
print(f"Built {OUT}: home + {len(states)} state pages, {n_growers} growers, {n_committed} committed, domain {DOMAIN}")
