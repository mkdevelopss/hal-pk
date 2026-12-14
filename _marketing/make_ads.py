import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import pathlib; ROOT = str(pathlib.Path(__file__).resolve().parents[1])
OUT = "/tmp/halads/out"
TMP = "/tmp/halads/tmp"
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
W, H = 1080, 1920
FL = (240, 83, 28); INK = (21, 20, 26); OK = (17, 121, 95)
F = lambda w, s: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf", s)
URL = "mkdevelopss.github.io/hal-pk"
P = {p["code"]: p for p in json.load(open(f"{ROOT}/products.json"))}

ADS = [
    ("H121", "Thand mein chai\nka intezar?", "2 litre, minton mein garam.\nChoolha nahi chahiye"),
    ("H131", "Light gayi,\nphone bhi band?", "Bara power bank,\nfast charging"),
    ("H138", "Subah bike pe\nthandi hawa?", "Poora chehra covered,\nthand aur dhool se bachao"),
    ("H136", "Tyre flat,\npump door?", "Ghar pe hawa bharein,\ncar aur bike dono"),
    ("H114", "Gardan aur chehre\nki thakan?", "Ghar pe massage,\ncordless aur rechargeable"),
    ("H127", "Raat ko machar\nsone nahi dete?", "Racket bhi, UV trap bhi.\nEk mein do"),
]


def wrap(d, text, font, maxw):
    out = []
    for para in text.split("\n"):
        line = ""
        for w in para.split():
            t = (line + " " + w).strip()
            if d.textlength(t, font=font) <= maxw: line = t
            else: out.append(line); line = w
        out.append(line)
    return out


def text_block(d, lines, font, x, y, fill, lh, center=False, shadow=True):
    for ln in lines:
        tx = (W - d.textlength(ln, font=font)) / 2 if center else x
        if shadow: d.text((tx + 3, y + 4), ln, font=font, fill=(0, 0, 0, 150))
        d.text((tx, y), ln, font=font, fill=fill); y += lh
    return y


def grad(im, top=True, bottom=True):
    g = Image.new("L", (1, H))
    for yy in range(H):
        a = 0
        if top and yy < 700: a = int(210 * (1 - yy / 700))
        if bottom and yy > H - 900: a = max(a, int(230 * ((yy - (H - 900)) / 900)))
        g.putpixel((0, yy), a)
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shade.putalpha(g.resize((W, H)))
    im.alpha_composite(shade)


def logo(d, x, y, s=1.0, light=True):
    r = int(64 * s); d.rounded_rectangle((x, y, x + r, y + r), int(18 * s), fill=FL)
    f = F("Black", int(44 * s)); d.text((x + r / 2, y + r / 2 + 2 * s), "h", font=f, fill="white", anchor="mm")
    f2 = F("Black", int(46 * s)); col = "white" if light else INK
    d.text((x + r + 14 * s, y + r / 2), "hal", font=f2, fill=col, anchor="lm")
    wx = x + r + 14 * s + d.textlength("hal", font=f2)
    d.text((wx, y + r / 2), ".", font=f2, fill=FL, anchor="lm"); wx += d.textlength(".", font=f2)
    d.text((wx, y + r / 2), "pk", font=f2, fill=col, anchor="lm")


def overlay_hook(code, hook, sub):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); grad(im); d = ImageDraw.Draw(im)
    logo(d, 60, 70, 0.8)
    y = text_block(d, wrap(d, hook, F("Black", 104), W - 120), F("Black", 104), 60, 200, "white", 118)
    text_block(d, wrap(d, sub, F("Bold", 56), W - 120), F("Bold", 56), 60, H - 430, (255, 215, 196), 70)
    im.save(f"{TMP}/{code}_o1.png")


def overlay_demo(code, p):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); grad(im, top=True, bottom=True); d = ImageDraw.Draw(im)
    logo(d, 60, 70, 0.8)
    y = text_block(d, wrap(d, p["name"], F("ExtraBold", 66), W - 120), F("ExtraBold", 66), 60, 190, "white", 78)
    y = H - 560
    for h in (p.get("hl") or [])[:3]:
        import re; h = re.sub(r"\s*\((per supplier[^)]*|supplier spec)\)", "", h).strip()
        lines = wrap(d, h, F("SemiBold", 46), W - 210)
        d.ellipse((60, y + 6, 112, y + 58), fill=OK); d.text((86, y + 32), "✓", font=F("Black", 36), fill="white", anchor="mm")
        y = text_block(d, lines, F("SemiBold", 46), 140, y, "white", 58) + 26
    im.save(f"{TMP}/{code}_o2.png")


def card_price(code, p):
    im = Image.new("RGB", (W, H), FL); d = ImageDraw.Draw(im)
    for i in range(0, H, 6):  # soft diagonal sheen
        d.line((0, i, W, i - 400), fill=(246, 104, 52), width=2)
    ph = Image.open(f"{ROOT}/{p['images'][0]}").convert("RGB"); ph.thumbnail((820, 820))
    mask = Image.new("L", ph.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, *ph.size), 48, fill=255)
    sh = Image.new("RGBA", (ph.width + 80, ph.height + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((40, 50, ph.width + 40, ph.height + 50), 48, fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(26)); im.paste(sh, ((W - sh.width) // 2, 170), sh)
    im.paste(ph, ((W - ph.width) // 2, 210), mask)
    y = 210 + ph.height + 80
    d.text((W / 2, y), "Sirf", font=F("Bold", 60), fill=(255, 228, 214), anchor="mt"); y += 80
    d.text((W / 2, y), f"Rs {int(p['price']):,}", font=F("Black", 150), fill="white", anchor="mt"); y += 190
    pill = "Cash on Delivery  ·  Poore Pakistan"
    f = F("Bold", 46); tw = d.textlength(pill, font=f)
    d.rounded_rectangle(((W - tw) / 2 - 36, y, (W + tw) / 2 + 36, y + 92), 46, fill=INK); d.text((W / 2, y + 46), pill, font=f, fill="white", anchor="mm"); y += 130
    d.text((W / 2, y), "7 din replacement · WhatsApp pe confirm", font=F("SemiBold", 40), fill=(255, 232, 220), anchor="mt")
    im.save(f"{TMP}/{code}_c3.png")


def card_cta(code, p):
    im = Image.new("RGB", (W, H), INK); d = ImageDraw.Draw(im)
    for r in range(900, 0, -12):  # orange glow
        a = int(70 * (1 - r / 900)); d.ellipse((W / 2 - r, 760 - r, W / 2 + r, 760 + r), fill=(21 + a * 2, 20 + a // 2, 26))
    logo(d, W / 2 - 210, 520, 2.0)
    d.text((W / 2, 780), "har masle ka hal", font=F("Bold", 56), fill=(255, 179, 143), anchor="mt")
    d.text((W / 2, 1020), "Order karein", font=F("Black", 96), fill="white", anchor="mt")
    f = F("Bold", 44); tw = d.textlength(URL, font=f)
    d.rounded_rectangle(((W - tw) / 2 - 40, 1170, (W + tw) / 2 + 40, 1270), 50, fill=FL); d.text((W / 2, 1220), URL, font=f, fill="white", anchor="mm")
    d.text((W / 2, 1330), "Link bio mein  ·  Product code " + code, font=F("SemiBold", 42), fill=(200, 196, 210), anchor="mt")
    d.text((W / 2, 1560), "Cash on Delivery · Free delivery Rs 2,400+", font=F("SemiBold", 40), fill=(160, 156, 170), anchor="mt")
    im.save(f"{TMP}/{code}_c4.png")


ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30", "-an"]
def run(args): subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def seg_still(img, ov, secs, out, zoom_in=True):
    n = int(secs * 30)
    z = "min(1+0.0012*on,1.12)" if zoom_in else "max(1.12-0.0012*on,1)"
    fc = (f"[0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:2,eq=brightness=-0.12[bg];"
          f"[0]scale=1040:1040:force_original_aspect_ratio=decrease,pad=1040:1040:(ow-iw)/2:(oh-ih)/2:color=white@0,"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1040x1040:fps=30[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1[v];[v][1]overlay=0:0")
    run(["-loop", "1", "-t", str(secs), "-i", img, "-loop", "1", "-t", str(secs), "-i", ov, "-filter_complex", fc, "-t", str(secs), *ENC, out])


def seg_video(vid, ov, start, secs, out):
    fc = (f"[0]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:2,eq=brightness=-0.12[bg];"
          f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v];[v][1]overlay=0:0")
    run(["-ss", str(start), "-t", str(secs), "-i", vid, "-loop", "1", "-t", str(secs), "-i", ov, "-filter_complex", fc, "-t", str(secs), *ENC, out])


def seg_card(img, secs, out):
    n = int(secs * 30)
    run(["-loop", "1", "-t", str(secs), "-i", img, "-vf", f"zoompan=z='min(1+0.0006*on,1.04)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps=30", "-t", str(secs), *ENC, out])


only = sys.argv[1:] or [a[0] for a in ADS]
for code, hook, sub in ADS:
    if code not in only: continue
    p = P[code]; imgs = [f"{ROOT}/{u}" for u in p["images"]]
    overlay_hook(code, hook, sub); overlay_demo(code, p); card_price(code, p); card_cta(code, p)
    segs = []
    seg_still(imgs[0], f"{TMP}/{code}_o1.png", 3, f"{TMP}/{code}_1.mp4"); segs.append(f"{TMP}/{code}_1.mp4")
    v = p.get("video")
    if v and os.path.exists(f"{ROOT}/{v}"):
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{ROOT}/{v}"]))
        seg_video(f"{ROOT}/{v}", f"{TMP}/{code}_o2.png", min(1.5, max(0, dur - 6.5)), min(6, dur), f"{TMP}/{code}_2.mp4"); segs.append(f"{TMP}/{code}_2.mp4")
    else:
        seg_still(imgs[1 % len(imgs)], f"{TMP}/{code}_o2.png", 3, f"{TMP}/{code}_2a.mp4", zoom_in=False)
        seg_still(imgs[2 % len(imgs)], f"{TMP}/{code}_o2.png", 3, f"{TMP}/{code}_2b.mp4"); segs += [f"{TMP}/{code}_2a.mp4", f"{TMP}/{code}_2b.mp4"]
    seg_card(f"{TMP}/{code}_c3.png", 3, f"{TMP}/{code}_3.mp4"); seg_card(f"{TMP}/{code}_c4.png", 3, f"{TMP}/{code}_4.mp4")
    segs += [f"{TMP}/{code}_3.mp4", f"{TMP}/{code}_4.mp4"]
    lst = f"{TMP}/{code}.txt"; open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    name = f"{OUT}/HalPk-ad-{code}-{p['slug'].rsplit('-',1)[0][:30]}.mp4"
    run(["-f", "concat", "-safe", "0", "-i", lst, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart", name])
    print("made", name, os.path.getsize(name) // 1024, "KB", flush=True)
