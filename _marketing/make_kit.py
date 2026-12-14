import json, shutil, os; os.makedirs("/tmp/halkit/img",exist_ok=True); os.makedirs("/tmp/halkit/vid",exist_ok=True)
from PIL import Image, ImageDraw, ImageFilter
import pathlib; R=str(pathlib.Path(__file__).resolve().parents[1]); K="/tmp/halkit"
FL=(240,83,28); INK=(21,20,26)
F=lambda w,s: __import__("PIL.ImageFont",fromlist=["x"]).truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf",s)
P={p['code']:p for p in json.load(open(f"{R}/products.json"))}
W,H=1080,1350
def post(code,hook,fn):
    p=P[code]; im=Image.new("RGB",(W,H),"white"); d=ImageDraw.Draw(im)
    ph=Image.open(f"{R}/{p['images'][0]}").convert("RGB"); ph.thumbnail((W,880))
    im.paste(ph,((W-ph.width)//2,150+(880-ph.height)//2))
    d.rectangle((0,0,W,150),fill=INK)
    d.text((50,75),hook,font=F("Black",54),fill="white",anchor="lm")
    d.rectangle((0,1030,W,H),fill=FL)
    d.text((50,1060),p['name'].split(',')[0][:36],font=F("Bold",42),fill=(255,232,220))
    d.text((50,1120),f"Rs {int(p['price']):,}",font=F("Black",110),fill="white")
    t="Cash on Delivery"; f=F("Bold",38); tw=d.textlength(t,font=f)
    d.rounded_rectangle((W-90-tw,1150,W-50,1226),38,fill=INK); d.text((W-70-tw/2,1188),t,font=f,fill="white",anchor="mm")
    d.text((50,1275),"hal.pk  ·  7 din replacement  ·  Poore Pakistan",font=F("SemiBold",34),fill=(255,232,220))
    im.save(f"{K}/img/{fn}.jpg",quality=88)
def combo(codes,fn):
    im=Image.new("RGB",(W,H),FL); d=ImageDraw.Draw(im)
    d.text((W/2,70),"Ghar ke har masle ka hal",font=F("Black",62),fill="white",anchor="mt")
    d.text((W/2,150),"Pehle order pe 10% OFF  ·  code PEHLA10",font=F("Bold",40),fill=(255,232,220),anchor="mt")
    s=480
    for i,c in enumerate(codes):
        x=40+(i%2)*(s+40); y=215+(i//2)*(s-170+25)
        ph=Image.open(f"{R}/{P[c]['images'][0]}").convert("RGB"); ph.thumbnail((s,s-170))
        box=Image.new("RGB",(s,s-170),"white"); box.paste(ph,((s-ph.width)//2,(s-170-ph.height)//2))
        m=Image.new("L",box.size,0); ImageDraw.Draw(m).rounded_rectangle((0,0,*box.size),28,fill=255); im.paste(box,(x,y),m)
        t=f"Rs {int(P[c]['price']):,}"; f=F("Black",34); tw=d.textlength(t,font=f)
        d.rounded_rectangle((x+14,y+s-170-64,x+44+tw,y+s-170-14),24,fill=INK); d.text((x+29,y+s-170-39),t,font=f,fill="white",anchor="lm")
    d.text((W/2,H-60),"Cash on Delivery  ·  mkdevelopss.github.io/hal-pk",font=F("Bold",38),fill="white",anchor="mm")
    im.save(f"{K}/img/{fn}.jpg",quality=88)
for code,hook in [("H121","Chai ka paani, minton mein"),("H131","Light gayi? Phone phir bhi on"),("H138","Bike pe thand ab nahi"),("H136","Petrol pump jaane ki zaroorat nahi"),("H114","Gardan ki thakan, ghar pe door"),("H127","Machar ka pakka hal")]:
    post(code,hook,f"day-{code}")
combo(["H121","H131","H138","H136","H114","H127"],"day7-combo")
import glob,os
for f in glob.glob("/tmp/halads/out/*.mp4"): shutil.copy(f,f"{K}/vid/{os.path.basename(f)}")
print(sorted(os.listdir(K+"/img")))
