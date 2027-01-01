"""Localized CI8 English SurfRide texture atlas regions. Palette and U8 structure remain exact."""
import csv,hashlib
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from swtd_native import textures,ci8,ci8_encode,pal,sha
from london_codec import u8
GAME=Path(__file__).resolve().parents[1]
TABLE=GAME/'ceviri'/'surfride_ci8.csv'
STYLES={
 'blue':((255,255,255,255),(0,49,139,255),(0,139,255,255)),
 'navy':((255,255,255,255),(0,41,106,255),(0,90,213,255)),
 'pink':((222,0,148,255),(255,255,255,255),(90,205,238,255)),
 'magenta':((255,255,255,255),(180,0,115,255),(255,0,170,255)),
 'red':((255,0,0,255),(255,255,255,255),None),
 'white':((255,255,255,255),None,None),
}
def table():
    rows=list(csv.DictReader(TABLE.open(encoding='utf-8-sig',newline='')))
    by=defaultdict(lambda:defaultdict(list)); uniq=set()
    for row in rows:
        key=(row['archive'],row['member'],row['texture'],row['x'],row['y'],row['w'],row['h'])
        assert key not in uniq and row['EN'] and row['TR'] and row['EN']!=row['TR']
        uniq.add(key);by[row['archive']][row['member']].append(row)
        assert row['archive'].startswith('SurfRide/') and row['archive'].endswith('_en.arc')
        assert row['style'] in STYLES
    return by
def roi(row):
    x,y,w,h=(int(row[c]) for c in ('x','y','w','h'))
    return x,y,x+w,y+h
def render(row,w,h):
    # High-resolution bold italic artwork, then fit into the exact original glyph rectangle.
    # The glyph bounds remain inside the original sprite UV region.
    style=row['style'];fill,outline,shadow=STYLES[style]
    s=8
    font=ImageFont.truetype(str(Path.home().anchor+'Windows/Fonts/'+('arialbd.ttf' if style=='white' else 'arialbi.ttf')),200)
    dummy=ImageDraw.Draw(Image.new('RGBA',(1,1)))
    stroke=0 if outline is None else (20 if style=='pink' else 13)
    dx,dy=(5,22) if style=='pink' else (0,6)
    box=dummy.textbbox((0,0),row['TR'],font=font,stroke_width=stroke+3)
    im=Image.new('RGBA',(box[2]-box[0]+80,box[3]-box[1]+80))
    p=(30-box[0],30-box[1]); d=ImageDraw.Draw(im)
    if shadow:d.text((p[0]+dx,p[1]+dy),row['TR'],font=font,fill=shadow,stroke_width=stroke+3,stroke_fill=shadow)
    d.text(p,row['TR'],font=font,fill=fill,stroke_width=stroke,stroke_fill=outline or fill)
    im=im.crop(im.getbbox())
    # Use a single-line asset as originally authored, scaling to fit; never expand the UV.
    aspect=im.width/im.height
    ww=min(w,max(1,round(h*aspect)));hh=min(h,max(1,round(w/aspect)))
    # Mild horizontal compression retains the original height, except very long labels.
    if hh<h and ww==w:hh=min(h,max(hh,round(h*.78)))
    im=im.resize((ww,hh),Image.Resampling.LANCZOS)
    out=Image.new('RGBA',(w,h))
    out.alpha_composite(im,((w-ww)//2,(h-hh)//2))
    assert out.getbbox()
    return np.asarray(out)
def quantize(rgba,p):
    # Nearest original native palette entry in premultiplied RGBA. Alpha-zero pixels
    # retain an existing transparent code, rather than introducing palette changes.
    def features(v):
        v=v.astype(np.float32)
        return np.column_stack((v[:,:3]*(v[:,3:4]/255),v[:,3]*1.5))
    unique,inv=np.unique(rgba.reshape(-1,4),axis=0,return_inverse=True)
    a,b=features(unique),features(p)
    inds=np.argmin(((a[:,None,:]-b[None,:,:])**2).sum(axis=2),axis=1)
    return inds.astype(np.uint8)[inv].reshape(rgba.shape[:2])
def patch_member(original,rows):
    out=bytearray(original);ts=textures(original);by=defaultdict(list);count=0
    assert all(row['sha256']==sha(original) for row in rows)
    for row in rows:by[int(row['texture'])].append(row)
    for i,rr in by.items():
        t=ts[i];_,w,h,fmt,o,n,p=t;assert fmt==9
        old=ci8(original,t);new=old.copy();colors=pal(original,p)
        touched=np.zeros(old.shape,bool)
        for row in rr:
            x1,y1,x2,y2=roi(row)
            assert 0<=x1<x2<=w and 0<=y1<y2<=h
            assert not touched[y1:y2,x1:x2].any()
            touched[y1:y2,x1:x2]=True
            v=old[y1:y2,x1:x2];alpha=colors[v][:,:,3]
            assert alpha.any() and alpha[0].any() and alpha[-1].any() and alpha[:,0].any() and alpha[:,-1].any()
            q=quantize(render(row,x2-x1,y2-y1),colors)
            # Retain original transparent pixels when both old and new are invisible.
            q[(alpha==0)&(colors[q][:,:,3]==0)]=v[(alpha==0)&(colors[q][:,:,3]==0)]
            assert (q!=v).any() and colors[q][:,:,3].any()
            new[y1:y2,x1:x2]=q;count+=1
        assert np.array_equal(new[~touched],old[~touched])
        out[o:o+n]=ci8_encode(new)
    assert len(out)==len(original)
    return bytes(out),count
def archive(original,members):
    out=bytearray(original);seen=set();count=0
    for m,o,n,_ in u8(original):
        if m not in members:continue
        assert m not in seen;seen.add(m)
        b,c=patch_member(original[o:o+n],members[m]);out[o:o+n]=b;count+=c
    assert seen==set(members)
    return bytes(out),count
