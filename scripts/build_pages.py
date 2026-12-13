"""Build step (runs on every deploy): one real page per product for Google and link previews,
sitemap.xml, robots.txt and a Facebook/Instagram catalogue feed (catalog.csv)."""
import csv, html, json, os, re
from datetime import date

C = json.load(open("config.json"))
SITE = (C.get("siteUrl") or "https://mkdevelopss.github.io/hal-pk/").rstrip("/") + "/"
P = [p for p in json.load(open("products.json")) if not p.get("hidden") and p.get("images")]
STORE = C.get("store", "Hal.pk")
WA = C.get("whatsapp", "")
E = lambda s: html.escape(str(s or ""), quote=True)
today = date.today().isoformat()


def deal_price(p):
    d = C.get("deal") or {}
    if d.get("id") == p["id"] and d.get("price") and str(d.get("until", "")) >= today:
        return int(d["price"])
    return int(p["price"])


def text_lines(desc):
    out = []
    for l in re.findall(r"<p>(.*?)</p>", desc or "", re.S):
        l = html.unescape(re.sub(r"<[^>]+>", "", l)).replace("**", "").strip(" •-?")
        if len(l) > 7 and not re.match(r"^(note|product code)\s*:", l, re.I):
            out.append(l)
    return out


TPL = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} – {price_txt} | Cash on Delivery Pakistan | {store}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="product"><meta property="og:title" content="{name} – {price_txt}"><meta property="og:description" content="{tag} Cash on Delivery all over Pakistan.">
<meta property="og:image" content="{img}"><meta property="og:url" content="{url}"><meta property="product:price:amount" content="{price}"><meta property="product:price:currency" content="PKR">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#f0531c"><link rel="manifest" href="../../manifest.json">
<link rel="icon" href="../../icon-192.png">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@800;900&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{ld}</script>
<style>
:root{{color-scheme:light}}*{{box-sizing:border-box;min-width:0}}body{{margin:0;font:16px/1.6 Inter,system-ui,sans-serif;color:#15141a;background:#fff}}
a{{color:inherit}}.w{{max-width:1100px;margin:auto;padding:0 18px}}
header{{border-bottom:1px solid #eee;position:sticky;top:0;background:#fff;z-index:5}}header .w{{display:flex;align-items:center;justify-content:space-between;height:64px}}
.logo{{font:900 26px Archivo,sans-serif;text-decoration:none;display:flex;gap:8px;align-items:center}}.logo em{{width:32px;height:32px;border-radius:9px;background:#f0531c;color:#fff;display:grid;place-items:center;font-style:normal}}.logo b{{color:#f0531c}}
.pg{{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:36px;padding:24px 0 60px}}
.gal{{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;border-radius:22px;background:#f4f3f1}}.gal img{{flex:none;width:100%;aspect-ratio:1;object-fit:contain;scroll-snap-align:start}}
.hint{{font-size:13px;color:#6b6776;margin:6px 0 0}}
h1{{font:900 clamp(28px,4vw,40px)/1.08 Archivo,sans-serif;margin:0 0 6px}}.tag{{color:#6b6776;font-size:18px;margin:0 0 14px}}
.price{{font:900 36px Archivo,sans-serif;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}.price s{{font:600 18px Inter;color:#999}}.price span{{font:700 13px Inter;background:#e6f5ef;color:#11795f;padding:5px 10px;border-radius:999px}}
ul{{padding-left:0;list-style:none}}li{{padding-left:28px;position:relative;margin:7px 0}}li::before{{content:"✓";position:absolute;left:0;width:20px;height:20px;border-radius:50%;background:#fff0e8;color:#f0531c;font-weight:900;font-size:12px;display:grid;place-items:center;top:2px}}
.btn{{display:flex;align-items:center;justify-content:center;min-height:54px;border-radius:999px;font:800 17px Archivo,sans-serif;text-decoration:none;margin-top:10px}}.f{{background:#f0531c;color:#fff}}.g{{background:#1fa855;color:#fff}}
.box{{background:#f4f3f1;border-radius:16px;padding:16px;margin-top:16px}}.box h2{{font:800 18px Archivo,sans-serif;margin:0 0 8px}}
table{{width:100%;border-collapse:collapse;font-size:15px}}td{{padding:7px 0;border-bottom:1px solid #e6e3de}}td:first-child{{color:#6b6776;width:42%}}
.rel{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px;padding-bottom:60px}}.rel a{{text-decoration:none;border:1px solid #eee;border-radius:16px;overflow:hidden}}.rel img{{width:100%;aspect-ratio:1;object-fit:cover;background:#f4f3f1}}.rel div{{padding:8px 10px;font-size:14px;font-weight:600}}.rel b{{display:block;color:#f0531c}}
@media(max-width:760px){{.pg{{grid-template-columns:1fr;gap:18px}}}}
</style></head><body>
<header><div class="w"><a class="logo" href="../../"><em>h</em><span>hal<b>.</b>pk</span></a><a href="../../#shop" style="font-weight:700">Shop all →</a></div></header>
<main class="w"><div class="pg"><div><div class="gal">{imgs}</div><p class="hint">{n_img} photos · swipe to see more</p></div>
<div><h1>{name}</h1><p class="tag">{tag}</p><div class="price">{price_txt}{was}<span>Cash on Delivery</span></div>
<ul>{hl}</ul>
<a class="btn f" href="../../#p-{qid}">Order now · Pay on delivery</a>
<a class="btn g" href="https://wa.me/{wa}?text={wa_txt}">Ask on WhatsApp</a>
<div class="box"><h2>Description</h2>{body}{specs}</div>
<div class="box"><h2>Delivery & returns</h2>Delivery anywhere in Pakistan in 2–5 working days. Cash on delivery. 7-day replacement if it arrives faulty.</div>
</div></div>
<h2 style="font:900 26px Archivo,sans-serif">You might also like</h2><div class="rel">{rel}</div></main>
</body></html>"""

os.makedirs("p", exist_ok=True)
try:
    from PIL import Image
    os.makedirs("img/t", exist_ok=True)
    for f in os.listdir("img/p"):
        t = "img/t/" + f
        if not os.path.exists(t):
            im = Image.open("img/p/" + f); im.thumbnail((480, 480)); im.save(t, "WEBP", quality=72, method=4)
    for f in os.listdir("img/t"):
        if not os.path.exists("img/p/" + f): os.remove("img/t/" + f)
except ImportError:
    pass
urls = [SITE]
for p in P:
    name = p.get("name") or p["title"]
    price = deal_price(p)
    url = f"{SITE}p/{p['slug']}/"
    urls.append(url)
    lines = text_lines(p.get("desc"))
    specs = [l.split(":", 1) for l in lines if re.match(r"^[A-Za-z][\w /()&-]{1,28}:\s*.{1,90}$", l)]
    text = [l for l in lines if not re.match(r"^[A-Za-z][\w /()&-]{1,28}:\s*.{1,90}$", l)]
    imgs_abs = [SITE + u for u in p["images"]]
    rel = [x for x in P if x["id"] != p["id"] and set(x.get("masla") or []) & set(p.get("masla") or [])][:8]
    desc_meta = f"{name}: {p.get('tag') or ''} Rs {price:,}. Cash on delivery all over Pakistan, 7-day replacement."
    ld = {"@context": "https://schema.org", "@type": "Product", "name": name, "image": imgs_abs, "description": p.get("tag") or name,
          "sku": p.get("code") or p["id"], "brand": {"@type": "Brand", "name": STORE},
          "offers": {"@type": "Offer", "url": url, "priceCurrency": "PKR", "price": price, "availability": "https://schema.org/InStock",
                     "itemCondition": "https://schema.org/NewCondition"}}
    page = TPL.format(
        title=E(name), price_txt=f"Rs {price:,}", store=E(STORE), desc=E(desc_meta), url=url, name=E(name), tag=E(p.get("tag") or ""),
        img=E(imgs_abs[0]), price=price, ld=json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"),
        imgs="".join(f'<img src="../../{E(u)}" alt="{E(name)} photo {i+1}"{" loading=lazy" if i else ""}>' for i, u in enumerate(p["images"])),
        n_img=len(p["images"]), was=f"<s>Rs {int(p['price']):,}</s>" if price < int(p["price"]) else "",
        hl="".join(f"<li>{E(h)}</li>" for h in (p.get("hl") or [])), qid=E(p["slug"]), wa=E(WA),
        wa_txt=E(__import__("urllib.parse").parse.quote(f"Assalam o Alaikum, I want to order: {name}\n{url}")),
        body="".join(f"<p>{E(t)}</p>" for t in text) or f"<p>{E(p.get('tag') or name)}</p>",
        specs=("<table>" + "".join(f"<tr><td>{E(k.strip())}</td><td>{E(v.strip())}</td></tr>" for k, v in specs) + "</table>") if specs else "",
        rel="".join(f'<a href="../{E(x["slug"])}/"><img src="../../{E(x["images"][0])}" alt="" loading="lazy"><div>{E(x.get("name") or x["title"])}<b>Rs {deal_price(x):,}</b></div></a>' for x in rel))
    os.makedirs(f"p/{p['slug']}", exist_ok=True)
    open(f"p/{p['slug']}/index.html", "w").write(page)

open("sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                               "".join(f"<url><loc>{E(u)}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
open("robots.txt", "w").write(f"User-agent: *\nAllow: /\nDisallow: /admin.html\nSitemap: {SITE}sitemap.xml\n")

with open("catalog.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "title", "description", "availability", "condition", "price", "sale_price", "link", "image_link", "additional_image_link", "brand", "google_product_category"])
    for p in P:
        name = p.get("name") or p["title"]
        d = " ".join([p.get("tag") or ""] + (p.get("hl") or [])) or name
        sp = deal_price(p)
        w.writerow([p.get("code") or p["id"][:100], name[:150], d[:5000], "in stock", "new", f"{int(p['price'])} PKR", f"{sp} PKR" if sp < int(p["price"]) else "",
                    f"{SITE}p/{p['slug']}/", SITE + p["images"][0], ",".join(SITE + u for u in p["images"][1:10]), STORE, ""])
print(f"Built {len(P)} product pages, sitemap.xml, robots.txt, catalog.csv")
