"""記事紹介用のInstagramカルーセル（1080x1350）を作る。
usage: make_article_carousel.py spec.json outdir
spec: {"title":..., "sub":..., "slides":[{"photo":..., "shop":..., "area":..., "menu":...}]}
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
BLACK="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
BOLD="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
F=lambda p,s: ImageFont.truetype(p,s)
W,H=1080,1350
RED,CREAM,INK="#B3261E","#FFF6E5","#3A2414"

def fit(d,text,font_path,size,maxw):
    while d.textlength(text,font=F(font_path,size))>maxw and size>20: size-=2
    return F(font_path,size)

spec=json.load(open(sys.argv[1],encoding="utf-8")); out=sys.argv[2]
n=len(spec["slides"])
for i,s in enumerate(spec["slides"],1):
    im=Image.new("RGB",(W,H),CREAM); d=ImageDraw.Draw(im)
    top=0
    if i==1:
        top=260
        d.rectangle([0,0,W,top],fill=RED)
        d.text((W//2,85),spec["sub"],font=F(BOLD,40),fill="#FFD166",anchor="mm")
        d.text((W//2,175),spec["title"],font=fit(d,spec["title"],BLACK,72,W-80),fill="white",anchor="mm")
    ph=H-top-300
    photo=ImageOps.fit(ImageOps.exif_transpose(Image.open(s["photo"])).convert("RGB"),(W,ph))
    im.paste(photo,(0,top))
    y=top+ph
    d.rectangle([0,y,W,H],fill=CREAM)
    d.text((60,y+40),s["area"],font=F(BOLD,34),fill=RED)
    d.text((60,y+88),s["shop"],font=fit(d,s["shop"],BLACK,64,W-120),fill=INK)
    d.text((60,y+185),s["menu"],font=fit(d,s["menu"],BOLD,38,W-120),fill=INK)
    d.text((W-50,H-40),f"{i}/{n}",font=F(BLACK,32),fill=RED,anchor="rm")
    im.save(os.path.join(out,f"soumatome-{i:02d}.jpg"),quality=90)
