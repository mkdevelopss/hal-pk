"""Import real products from Markaz product/listing links into products.json + img/p/.
Reads links from import.txt (one per line). Runs in GitHub Actions."""
import json, os, re, sys, html, io, math, time
from urllib.parse import urljoin, urlparse
import requests
from PIL import Image

MARKUP = float(os.environ.get("MARKUP", "0.35"))
MAX_IMG = 6
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
S = requests.Session(); S.headers.update(UA)
IMG_RE = re.compile(r'https?://[^\s"\'<>\\]+?\.(?:jpe?g|png|webp)(?:\?[^\s"\'<>\\]*)?', re.I)
VID_RE = re.compile(r'https?://[^\s"\'<>\\]+?\.(?:mp4|m3u8)(?:\?[^\s"\'<>\\]*)?', re.I)

def get(u):
    for i in range(3):
        try:
            r = S.get(u, timeout=30)
            if r.status_code == 200: return r
            print("  HTTP", r.status_code, u)
        except Exception as e: print("  err", e)
        time.sleep(2)
    return None

def walk(o, out):
    if isinstance(o, dict):
        for v in o.values(): walk(v, out)
    elif isinstance(o, list):
        for v in o: walk(v, out)
    elif isinstance(o, str): out.append(o)

def ldjson(doc):
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', doc, re.S):
        try: d = json.loads(m.group(1).strip())
        except Exception: continue
        for x in (d if isinstance(d, list) else d.get("@graph", [d]) if isinstance(d, dict) else []):
            if isinstance(x, dict) and "Product" in str(x.get("@type")): return x
    return {}

def meta(doc, prop):
    m = re.search(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']*)' % re.escape(prop), doc, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']%s["\']' % re.escape(prop), doc, re.I)
    return html.unescape(m.group(1)) if m else ""

def num(x):
    try: return float(re.sub(r"[^\d.]", "", str(x)))
    except Exception: return 0.0

def sell(cost):
    if not cost: return 0
    return max(99, math.ceil((cost * (1 + MARKUP) + 1) / 100) * 100 - 1)

def scrape(url):
    r = get(url)
    if not r: return None
    doc = r.text
    ld = ldjson(doc)
    pid = (re.search(r'/(\d{5,})/?$', urlparse(url).path) or re.search(r'(\d{5,})', url))
    pid = pid.group(1) if pid else str(abs(hash(url)) % 10**8)
    slug = urlparse(url).path.rstrip("/").split("/")[-2] if pid else "product"
    title = ld.get("name") or meta(doc, "og:title") or (re.search(r"<title>(.*?)</title>", doc, re.S) or [None, ""])[1]
    title = html.unescape(re.sub(r"\s*[|\-–]\s*Markaz.*$", "", str(title))).strip()
    desc = ld.get("description") or meta(doc, "og:description") or meta(doc, "description")
    offers = ld.get("offers") or {}
    if isinstance(offers, list): offers = offers[0] if offers else {}
    cost = num(offers.get("price") or offers.get("lowPrice") or meta(doc, "product:price:amount"))
    if not cost:
        m = re.search(r'(?:Rs\.?|PKR)\s*([\d,]{3,7})', doc)
        cost = num(m.group(1)) if m else 0
    imgs = []
    li = ld.get("image")
    for x in (li if isinstance(li, list) else [li] if li else []):
        imgs.append(x.get("url") if isinstance(x, dict) else x)
    og = meta(doc, "og:image")
    if og: imgs.append(og)
    strings = []
    nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', doc, re.S)
    if nd:
        try: walk(json.loads(nd.group(1)), strings)
        except Exception: pass
    page = doc.replace("\\/", "/").replace("\\u002F", "/")
    cut = re.search(r"(related products|similar products|you may also like|more from|customers also|recommended for you|people also)", page, re.I)
    if cut: page = page[:cut.start()]
    blob = page
    host = urlparse(og).netloc if og else ""
    for u in IMG_RE.findall(blob):
        if any(b in u.lower() for b in ("logo", "icon", "favicon", "sprite", "placeholder", "avatar", "banner", "app-store", "play-store")): continue
        if host and urlparse(u).netloc != host and "product" not in u.lower(): continue
        imgs.append(u)
    vids = [v for v in VID_RE.findall(blob)]
    avail = str(offers.get("availability", "")).lower()
    oos = "outofstock" in avail or bool(re.search(r"out of stock|sold out|not available", doc[:200000], re.I) and "instock" not in avail)
    # prefer photos stored next to the main (og) photo: other products' photos live elsewhere
    if og:
        base = og.rsplit("/", 1)[0]
        near = [u for u in imgs if u and str(u).startswith(base)]
        if len(near) >= 2: imgs = near
    seen, uniq = set(), []
    for u in imgs:
        if not u: continue
        u = urljoin(url, html.unescape(u))
        key = re.sub(r"[?#].*$", "", u)
        key = re.sub(r"(_|-)?\d{2,4}x\d{2,4}", "", key)
        if key in seen: continue
        seen.add(key); uniq.append(u)
    return {"pid": pid, "slug": slug, "title": title, "desc": desc, "cost": cost, "imgs": uniq, "video": vids[0] if vids else "", "url": url, "oos": oos}

JUNK = re.compile(r"\b(most trending|best|latest edition|new|hot sale|high quality|premium quality|free delivery|original)\b", re.I)
def nice_title(t):
    t = re.split(r"\s[|]\s|\s-\s", t)[0]
    t = re.sub(r"\(.*?\)", "", JUNK.sub("", t))
    t = re.sub(r"\s{2,}", " ", t).strip(" ,-")
    return (t[:1].upper() + t[1:])[:70]

def auto_copy(desc):
    lines = [re.sub(r"^[\s•\-*?]+", "", x).replace("**", "").strip() for x in re.split(r"\n+", desc or "")]
    feats, tag = [], ""
    for l in lines:
        if not l or re.match(r"^(material|colou?r|package|note|product code|size|weight|length|width|height|key features|highlights|short description)\b", l, re.I): continue
        if ":" in l and len(l.split(":")[0]) < 40 and len(l) < 120: l = l.split(":", 1)[1].strip() if len(l.split(":", 1)[1].strip()) > 25 else l
        if not tag and len(l) > 40: tag = re.split(r"(?<=[.!])\s", l)[0][:120]; continue
        if 12 < len(l) < 95: feats.append(l.rstrip("."))
    return tag, feats[:4]

def ahash(path):
    im = Image.open(path).convert("L").resize((12, 12))
    px = list(im.tobytes()); avg = sum(px) / len(px)
    return int("".join("1" if v > avg else "0" for v in px), 2)

def save_imgs(pid, urls):
    out = []
    os.makedirs("img/p", exist_ok=True)
    for u in urls:
        if len(out) >= MAX_IMG: break
        r = get(u)
        if not r: continue
        try:
            im = Image.open(io.BytesIO(r.content))
            if min(im.size) < 250: continue
            im = im.convert("RGB"); im.thumbnail((1000, 1000))
            path = f"img/p/{pid}-{len(out)+1}.webp"
            im.save(path, "WEBP", quality=80, method=4)
            out.append(path)
        except Exception as e: print("  bad image", u, e)
    return out

def expand(url):
    if "/shop/product/" in url: return [(url, False)]
    r = get(url)
    if not r: return []
    links = list(dict.fromkeys(re.findall(r'href=["\'](/shop/product/[^"\']+)', r.text)))
    print(f"  listing {url}: {len(links)} products")
    lim = int(os.environ.get("LIST_LIMIT", "24"))
    return [(urljoin(url, l), True) for l in links[:lim * 3]][: lim * 3]

def dedupe(P):
    """Drop repeated photos inside a product, and photos that belong to another product
    (kept where they appear earliest in that product's gallery)."""
    seen = {}
    for p in P:
        for i, path in enumerate(p.get("images", [])):
            if not path.startswith("img/p/") or not os.path.exists(path): continue
            h = ahash(path)
            match = next((k for k in seen if bin(k ^ h).count("1") <= 10), None)
            if match is None: seen[h] = (p["id"], i, path); continue
            pid, j, keep = seen[match]
            if pid == p["id"] or j <= i: drop = path
            else: drop = keep; seen[match] = (p["id"], i, path)
            for q in P:
                if drop in q["images"] and len(q["images"]) > 1: q["images"].remove(drop)
    removed = 0
    used = {u for p in P for u in p["images"]}
    for f in os.listdir("img/p"):
        if f"img/p/{f}" not in used: os.remove(f"img/p/{f}"); removed += 1
    print(f"Removed {removed} duplicate or unrelated photos.")

PRIV_F = "_private/products-private.json"
def load_all():
    P = json.load(open("products.json")) if os.path.exists("products.json") else []
    priv = json.load(open(PRIV_F)) if os.path.exists(PRIV_F) else {}
    for p in P: p.update(priv.get(p.get("code"), {}))
    return P

def localize_videos(P):
    """Copy supplier videos into vid/ so the store never links to the supplier."""
    os.makedirs("vid", exist_ok=True)
    for p in P:
        v = p.get("video") or ""
        if not v.startswith("http") or "youtu" in v or not p.get("code"): continue
        try:
            r = S.get(v, timeout=60, stream=True)
            if r.status_code != 200: print("  video failed", p["code"], r.status_code); continue
            path = f"vid/{p['code'].lower()}.mp4"; size = 0
            with open(path, "wb") as f:
                for chunk in r.iter_content(1 << 16):
                    size += len(chunk)
                    if size > 30 * 1024 * 1024: break
                    f.write(chunk)
            if size > 30 * 1024 * 1024: os.remove(path); p["video"] = ""; print("  video too big, dropped", p["code"]); continue
            p["video"] = path; print(f"  video saved {path} ({size // 1024} KB)")
        except Exception as e: print("  video error", p["code"], e)

def save_all(P):
    localize_videos(P)
    os.makedirs("_private", exist_ok=True)
    priv = {p["code"]: {k: p[k] for k in ("id", "sku", "cost", "source") if k in p} for p in P if p.get("code")}
    json.dump(priv, open(PRIV_F, "w"), ensure_ascii=False, indent=1)
    pub = []
    for p in P:
        q = {k: v for k, v in p.items() if k not in ("sku", "cost", "source")}
        q["id"] = p.get("code") or p["id"]
        q["variants"] = [{k: v for k, v in x.items() if k != "sku"} for x in q.get("variants", [])]
        pub.append(q)
    json.dump(pub, open("products.json", "w"), ensure_ascii=False, indent=1)

def sync():
    """Daily: refresh cost and stock for every product; reprice auto-priced ones; hide unavailable ones."""
    P = load_all()
    changed = 0
    for p in P:
        u = p.get("source")
        if not u: continue
        d = scrape(u)
        if not d or not d["title"]:
            if not p.get("hidden"): p["hidden"] = True; p["hiddenReason"] = "Markaz page not found"; changed += 1
            print("  hidden (page gone):", p["id"]); continue
        if d["oos"]:
            if not p.get("hidden"): p["hidden"] = True; p["hiddenReason"] = "Out of stock on Markaz"; changed += 1
            print("  hidden (out of stock):", p["id"]); continue
        if p.get("hiddenReason"): p.pop("hidden", None); p.pop("hiddenReason", None); changed += 1; print("  back in stock:", p["id"])
        if d["cost"] and d["cost"] != p.get("cost"):
            print(f'  cost {p.get("cost")} -> {d["cost"]}:', p["id"]); p["cost"] = d["cost"]; changed += 1
            if p.get("autoPrice", True): p["price"] = sell(d["cost"])
            elif p["price"] < d["cost"] * 1.1: p["hidden"] = True; p["hiddenReason"] = "Markaz cost rose above your price"
        time.sleep(0.5)
    save_all(P)
    print(f"Sync done: {changed} changes across {len(P)} products.")

def main():
    if os.environ.get("MODE") == "sync": return sync()
    raw = [l.strip() for l in open("import.txt") if l.strip() and not l.startswith("#")]
    lim = int(os.environ.get("LIST_LIMIT", "10")); lo, hi = float(os.environ.get("MIN_COST", "400")), float(os.environ.get("MAX_COST", "6000"))
    P = [p for p in load_all() if not p.get("demo")]
    by = {p["id"]: p for p in P}
    blocked = set(json.load(open("blocked.json"))) if os.path.exists("blocked.json") else set()
    hashes = []
    for p in P:
        try: hashes.append(ahash(p["images"][0]))
        except Exception: pass
    ok = 0
    for line in raw:
        got = 0
        for u, listed in dict.fromkeys(expand(line)):
            if listed and got >= lim: break
            if any(p.get("source") == u for p in P) and listed: continue
            m = re.search(r"/(\d{5,})/?$", u)
            if m and m.group(1) in blocked: continue
            print("•", u)
            d = scrape(u)
            if not d or not d["title"]: print("  skipped: no product data"); continue
            if d["oos"]: print("  skipped: out of stock"); continue
            if listed and not (lo <= (d["cost"] or 0) <= hi): print(f'  skipped: cost {d["cost"]} outside {lo}-{hi}'); continue
            pid = f'{d["slug"][:60]}-{d["pid"]}'
            old = by.get(pid, {})
            imgs = save_imgs(pid, d["imgs"])
            if not imgs: print("  skipped: no usable photos"); continue
            if not old:
                h = ahash(imgs[0])
                if any(bin(h ^ x).count("1") <= 10 for x in hashes):
                    for f in imgs: os.remove(f)
                    print("  skipped: duplicate of a product you already have"); continue
                hashes.append(h)
            tag, hl = auto_copy(d["desc"])
            p = {"id": pid, "title": d["title"], "name": nice_title(d["title"]), "tag": tag, "hl": hl,
                 "desc": "".join(f"<p>{html.escape(x.strip())}</p>" for x in re.split(r"\n+", d["desc"] or "") if x.strip()),
                 "images": imgs, "cost": d["cost"], "price": old.get("price") or sell(d["cost"]), "autoPrice": old.get("autoPrice", True), "compare": old.get("compare", 0),
                 "sku": f'MKZ-{d["pid"]}', "variants": old.get("variants", []), "masla": old.get("masla", []),
                 "video": old.get("video") or d["video"], "featured": old.get("featured", False), "source": u}
            for k in ("name", "tag", "hl", "specs", "box", "hidden", "code", "slug"):
                if k in old: p[k] = old[k]
            if pid in by: P[P.index(by[pid])] = p
            else: P.append(p)
            by[pid] = p; ok += 1; got += 1
            print(f'  ✓ {p["name"]} · cost {d["cost"]} → sell {p["price"]} · {len(imgs)} photos{" · video" if p["video"] else ""}')
    dedupe(P)
    nxt = max([int(p["code"][1:]) for p in P if p.get("code")] or [100])
    for p in P:
        if not p.get("code"): nxt += 1; p["code"] = f"H{nxt}"
        if not p.get("slug"):
            p["slug"] = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", (p.get("name") or p["title"]).lower())).strip("-")[:50].rstrip("-") + "-" + p["code"].lower()
    for p in P:  # photo file names use your own code, never the Markaz id
        new = []
        for i, f in enumerate(p.get("images", [])):
            t = f"img/p/{p['code'].lower()}-{i+1}.webp"
            if f != t and os.path.exists(f): os.replace(f, t + ".tmp")
            new.append(t)
        for t in new:
            if os.path.exists(t + ".tmp"): os.replace(t + ".tmp", t)
        p["images"] = new
    save_all(P)
    print(f"Imported {ok} products. Catalogue now has {len(P)} products.")

if __name__ == "__main__": main()
