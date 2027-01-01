"""Generate English GEOM safety text only; preserve every other native byte."""
import csv,collections
from PIL import Image,ImageDraw,ImageFont
from edb_codec import ROOT
from strap_codec import *

REGIONS={"A":((464,240,772,288),(232,376,792,452)),"B":((484,240,772,340),(232,376,792,452))}
SAFE={"A":((448,232,800,320),(224,376,800,464)),"B":((464,232,800,352),(224,376,800,464))}

def load_rows():
    with (ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:r=list(csv.DictReader(f))
    assert [x['screen'] for x in r]==['A','B'] and [x['tiles'] for x in r]==['0,1','2,3'] and all(x['section']=='08030002' for x in r)
    return r

def draw_screen(src,row):
    import os
    if os.environ.get("RIAP52_STRAP_MODE")!="generated":
        from strap_work import render
        return render(src,row)
    im=Image.new('RGBA',(1024,512));im.paste(src[0],(0,0));im.paste(src[1],(512,0));d=ImageDraw.Draw(im)
    rects=REGIONS[row['screen']];bg=(247,244,255,255)
    for l,t,r,b in rects:d.rectangle((l,t,r-1,b-1),fill=bg)
    font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',20);lines=row['TR_gray'].splitlines();assert len(lines)==(2 if row['screen']=='A' else 3)
    x=465 if row['screen']=='A' else 488
    for i,tx in enumerate(lines):assert tx and d.textlength(tx,font=font)<=rects[0][2]-x;d.text((x,238+i*25),tx,font=font,fill=(90,90,96,255))
    font=ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf',23);lines=row['TR_blue'].splitlines();assert len(lines)==3
    for i,tx in enumerate(lines):assert tx and d.textlength(tx,font=font)<=rects[1][2]-233;d.text((233,374+i*26),tx,font=font,fill=(0,170,217,255))
    return im

def allowed(rects,safe,src,level,tile,x,y):
    # Source-proven artwork exclusion: any block with warm/red/other art hue is untouched.
    scale=1<<level;xl=(tile*src.width+x)*scale;yl=y*scale;xr=xl+4*scale;yr=yl+4*scale
    if not any(xl<r and l<xr and yl<b and t<yr for l,t,r,b in rects):return False
    # Lowest mips mix art and writing; only alter readable mip levels. Base rectangles align 4px.
    if level>4:return False
    if not any(l<=xl and xr<=r and t<=yl and yr<=b for l,t,r,b in (rects if level==0 else safe)):return False
    # source gray or cyan foreground and lavender background only, never warm skin, red, or dark blue drawings
    for yy in range(y,y+4):
        for xx in range(x,x+4):
            r,g,b,a=src.getpixel((xx,yy))
            if a!=255 or not ((abs(r-g)<25 and b>=r-12) or (b>=g and g>=r and g>=110)):return False
    return True

def build():
    b=load_source();out=bytearray(b[SEC:SEC+SEC_SIZE]);r=load_rows();stats=collections.Counter()
    for i,row in enumerate(r):
        p0,p1=TEX[i*2:i*2+2];bases=[decode(b[p:p+131072],512) for p in (p0,p1)];whole=draw_screen(bases,row)
        for tile,p in enumerate((p0,p1)):
            for lv,size,offset,sz in level_map(p):
                if lv>4:continue
                old=b[offset:offset+sz];src=decode(old,size);target=whole.resize((size*2,size),Image.Resampling.LANCZOS).crop((tile*size,0,(tile+1)*size,size));encoded=encode(target)
                for x,y,a in blocks(size):
                    if not allowed(REGIONS[row['screen']],SAFE[row['screen']],src,lv,tile,x,y):continue
                    block=encoded[a:a+8]
                    if lv==0 and all(target.getpixel((xx,yy))==(247,244,255,255) for yy in range(y,y+4) for xx in range(x,x+4)):
                        # The source blank texture donor decodes to exactly this background.
                        assert old[:8]==bytes.fromhex('f7bff79fffffffff');block=old[:8]
                        if all(src.getpixel((xx,yy))==(247,244,255,255) for yy in range(y,y+4) for xx in range(x,x+4)):block=old[a:a+8]
                    if old[a:a+8]!=block:out[offset-SEC+a:offset-SEC+a+8]=block;stats[lv]+=1
    return bytes(out),dict(stats)
