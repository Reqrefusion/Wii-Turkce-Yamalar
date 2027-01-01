#!/usr/bin/env python3
"""Source-bound native score labels and standard wrist-strap safety text."""
import csv,struct,re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import opening_subtitles as O
G=Path(__file__).resolve().parents[1]
CSV=G/'ceviri/ui_safety.csv'
NAMES={'FONT03EEN','FONT06EEN','STRAPAEEN','STRAPBEEN'}
def filename(n):return 'ui_'+n.lower()+'.bin'
def tex(raw):
    assert raw[:4]==b'bres' and raw[128:132]==b'TEX0'
    t=128;dat=t+struct.unpack_from('>I',raw,t+16)[0]
    w,h,fmt,levels=struct.unpack_from('>HHII',raw,t+28)
    assert dat==192 and fmt in (3,4) and levels==1 and w%4==h%4==0 and dat+w*h*2<=len(raw)
    return dat,w,h,fmt
def box_sprite(spr,i,w,h):
    p=struct.unpack_from('>I',spr,24)[0]+i*40
    assert spr[:4]==b'SPRX' and i<spr[5] and spr[p:p+2]==b'\0('
    _,_,u,v,_,_,u2,v2=struct.unpack_from('>8f',spr,p+8)
    return tuple(round(k) for k in (u*w,v*h,u2*w,v2*h))
def pos(w,x,y):return ((y//4)*(w//4)+x//4)*32+(y%4*4+x%4)*2
def pixel(raw,w,x,y):return raw[pos(w,x,y):pos(w,x,y)+2]
def draw_mask(text,w,h,size,bold=False,stroke=0):
    # Supersample, preserving original line count and shrinking width only if needed.
    sc=4;im=Image.new('L',(w*sc,h*sc));d=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if bold else 'arial.ttf'),size*sc)
    lines=text.split('\n');pitch=h*sc/len(lines)
    for i,line in enumerate(lines):
        sw=round(stroke*sc);bb=font.getbbox(line,stroke_width=sw)
        tw,th=bb[2]-bb[0],bb[3]-bb[1]
        part=Image.new('L',(tw+4*sc,th+2*sc));pd=ImageDraw.Draw(part)
        pd.text((2*sc-bb[0],sc-bb[1]),line,font=font,fill=255,stroke_width=sw,stroke_fill=255)
        ww=min(round(part.width*.88),(w-3)*sc)
        assert ww>=part.width*.55 and part.height<=pitch+2*sc,(line,w,h,size)
        part=part.resize((ww,part.height),Image.Resampling.LANCZOS)
        y=round((i+.5)*pitch-part.height/2)
        assert 0<=y and y+part.height<=h*sc,(line,w,h)
        im.paste(part,(sc,y))
    return im.resize((w,h),Image.Resampling.LANCZOS)
def rgb565(r,g,b):return ((r*31+127)//255<<11)|((g*63+127)//255<<5)|((b*31+127)//255)
def rgb(v):return (v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31
def apply(d,w,h,fmt,r,box):
    x,y,x2,y2=box;ww=x2-x;hh=y2-y;size=int(r['size'])
    from safety_work import image
    proof={**r,'texture_size':[w,h],'format':fmt,'native_box':list(box)}
    if fmt==3:
        assert r['kind']=='ia8'
        def make():
            alpha=draw_mask(r['TR'],ww,hh,size,True,0.6 if size>15 else 0.3)
            ink=draw_mask(r['TR'],ww,hh,size,True,0)
            plane=Image.new('L',(ww,hh));plane.putdata([min(a,i) for a,i in zip(alpha.getdata(),ink.getdata())])
            return Image.merge('LA',(plane,alpha)),{}
        im,_=image('ia8',proof,make);assert im.size==(ww,hh) and im.mode=='LA'
        values=[bytes((a,i)) for i,a in im.getdata()];assert all(a>=i for i,a in im.getdata())
    else:
        assert r['kind']=='rgb565'
        # The hand/controller and warning diagrams lie outside these boxes.
        # Every source non-white pixel must be grayscale/cyan anti-aliasing.
        for yy in range(y,y2):
            for xx in range(x,x2):
                rr,gg,bb=rgb(int.from_bytes(pixel(d,w,xx,yy),'big'))
                assert rr<=gg+9 and gg<=bb+9,(r['member'],xx,yy)
        mask,_=image('rgb565',proof,lambda:(draw_mask(r['TR'],ww,hh,size,False),{}));assert mask.size==(ww,hh) and mask.mode=='L'
        c=bytes.fromhex(r['color'])
        values=[rgb565(*[(255*(255-a)+v*a+127)//255 for v in c]).to_bytes(2,'big') for a in mask.getdata()]
    for yy in range(hh):
        for xx in range(ww):
            p=pos(w,x+xx,y+yy);d[p:p+2]=values[yy*ww+xx]
def build(source):
    rows=list(csv.DictReader(CSV.open(encoding='utf-8-sig',newline='')))
    assert len(rows)==11 and {r['member'] for r in rows}==NAMES
    out={};orig={};used={}
    with (source/'files/texture_eu.arc').open('rb') as f:
        idx=O.index(f);assert len(idx)==555
        for r in rows:
            n=r['member']
            if n not in orig:
                off,b=O.member(f,idx,n);dat,w,h,fmt=tex(b)
                orig[n]=(off,b);out[n]=bytearray(b[dat:dat+w*h*2]);used[n]=set()
            off,b=orig[n];dat,w,h,fmt=tex(b)
            assert r['source_sha256']==O.sha(b)
            with (source/'files'/r['archive']).open('rb') as a:_,spr=O.member(a,O.index(a),r['sprite'])
            assert r['sprx_sha256']==O.sha(spr)
            box=tuple(map(int,r['box'].split()));x,y,x2,y2=box
            native=box_sprite(spr,int(r['frame']),w,h)
            if fmt==3:assert box==native
            else:assert native[0]<=x<x2<=native[2] and native[1]<=y<y2<=native[3]
            assert r['EN'].count('\n')==r['TR'].count('\n')
            pts={(xx,yy) for yy in range(y,y2) for xx in range(x,x2)}
            assert not used[n].intersection(pts);used[n].update(pts)
            apply(out[n],w,h,fmt,r,box)
    parts=[]
    for n,(off,b) in orig.items():
        dat,w,h,fmt=tex(b);old=b[dat:dat+w*h*2];new=bytes(out[n]);assert old!=new
        assert all(pixel(old,w,x,y)==pixel(new,w,x,y) for y in range(h) for x in range(w) if (x,y) not in used[n])
        parts.append((n,off+dat,new))
    return parts,len(rows)
