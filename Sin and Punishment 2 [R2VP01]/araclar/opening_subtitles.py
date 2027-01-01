#!/usr/bin/env python3
"""Native NARC BRRES IA4 subtitle sprites, opening scene only."""
import csv,struct,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
G=Path(__file__).resolve().parents[1]
CSV=G/'ceviri/opening_subtitles.csv'
FONT=Path('C:/Windows/Fonts/arialbi.ttf')
MEMBERS=('TX0_0_01_EN','TX0_0_02_EN','TX0_0_03_EN')
def sha(b):return hashlib.sha256(b).hexdigest()
def index(f):
    h=f.read(16);assert h[:4]==b'NARC'
    n,nt,base=struct.unpack('>III',h[4:])
    f.seek(0);hdr=f.read(base);st=16+n*16;out={}
    for i in range(n):
        al,no,off,sz=struct.unpack_from('>IIII',hdr,16+i*16)
        name=hdr[st+no:].split(b'\0')[0].decode('ascii')
        assert name not in out and base+off+sz<=f.seek(0,2)
        out[name]=(base+off,sz)
    return out
def member(f,idx,name):
    off,n=idx[name];f.seek(off);b=f.read(n);assert len(b)==n
    return off,b
def tex(b):
    assert b[:4]==b'bres' and b[128:132]==b'TEX0'
    t=128;dat=t+struct.unpack_from('>I',b,t+0x10)[0]
    w,h,fmt=struct.unpack_from('>HHI',b,t+0x1c)
    assert fmt==2 and w==512 and h in (256,512) and dat==192
    assert dat+w*h<=len(b)
    return dat,w,h
def frames(spr,textures):
    assert spr[:4]==b'SPRX' and spr[4:6]==bytes((3,17))
    p=struct.unpack_from('>I',spr,24)[0];assert p==100
    for i,name in enumerate(MEMBERS):
        assert spr[32+i*16:48+i*16].rstrip(b'\0').decode().upper()==name+'.TGA'
    out=[]
    for i in range(17):
        q=p+i*40;assert spr[q:q+2]==b'\0('
        name=MEMBERS[spr[q+2]]
        _,w,h=tex(textures[name][1])
        x,y,u,v,x2,y2,u2,v2=struct.unpack_from('>8f',spr,q+8)
        box=tuple(round(z) for z in (u*w,v*h,u2*w,v2*h))
        assert box[0]==0 and box[2]==w and box[1]%4==box[3]%4==0 and x2-x==w and y-y2==box[3]-box[1]
        out.append((name,box))
    return out
def render(text,w,h):
    # Original atlas uses 24px italic bold glyphs inside 48/80px frame rectangles.
    scale=4;lines=text.split('\n');assert len(lines)==(1 if h==48 else 2)
    f=ImageFont.truetype(str(FONT),30*scale)
    # Draw each line into its own high-resolution centered typographic cell.
    alpha=Image.new('L',(w*scale,h*scale));intensity=Image.new('L',alpha.size)
    for j,line in enumerate(lines):
        box=f.getbbox(line,stroke_width=2*scale);tw=box[2]-box[0];th=box[3]-box[1]
        a=Image.new('L',(tw+4*scale,th+4*scale));white=Image.new('L',a.size)
        xy=(2*scale-box[0],2*scale-box[1])
        ImageDraw.Draw(a).text(xy,line,font=f,fill=255,stroke_width=2*scale,stroke_fill=255)
        ImageDraw.Draw(white).text(xy,line,font=f,fill=255)
        # Match the original narrow face; reduce only when the text would clip.
        dest_w=min(round(a.width*0.83), (w-12)*scale)
        assert dest_w>=round(a.width*.63),text
        a=a.resize((dest_w,a.height),Image.Resampling.LANCZOS);white=white.resize(a.size,Image.Resampling.LANCZOS)
        # 32px baseline advance, block vertically centered.
        cy=round((h/2+(j-(len(lines)-1)/2)*32)*scale)
        pos=((w*scale-a.width)//2,cy-a.height//2)
        assert pos[0]>=0 and pos[1]>=0 and pos[1]+a.height<=h*scale
        alpha.paste(a,pos);intensity.paste(white,pos)
    alpha=alpha.resize((w,h),Image.Resampling.LANCZOS);intensity=intensity.resize((w,h),Image.Resampling.LANCZOS)
    # IA4: high nibble alpha, low nibble intensity. Transparent stroke retains native black outline.
    q=[(round(a/17)<<4)|min(round(i/17),round(a/17)) for a,i in zip(alpha.getdata(),intensity.getdata())]
    return bytes(q)
def tile(pix,w,h):
    return bytes(pix[y*w+x] for by in range(0,h,4) for bx in range(0,w,8) for y in range(by,by+4) for x in range(bx,bx+8))
def build(source):
    from subtitle_editable import check_scope
    check_scope('opening')
    with (source/'files/s00datcom.arc').open('rb') as f:
        idx=index(f);_,spr=member(f,idx,'TX0_0_EN')
    with (source/'files/texture_eu.arc').open('rb') as f:
        idx=index(f);assert len(idx)==555
        textures={name:member(f,idx,name) for name in MEMBERS}
    fs=frames(spr,textures)
    with CSV.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==17
    patched={k:bytearray(v[1]) for k,v in textures.items()};changes=0
    for i,(r,(name,box)) in enumerate(zip(rows,fs)):
        assert int(r['frame'])==i and r['member']==name and r['box']==' '.join(map(str,box))
        raw=textures[name][1];assert r['source_sha256']==sha(raw) and r['sprx_sha256']==sha(spr)
        assert r['EN'].count('\n')==r['TR'].count('\n')
        if r['EN']==r['TR']:continue
        dat,w,h=tex(raw);x,y,x2,y2=box
        import subtitle_editable as E
        p=dat+y*w
        pix=E.load('opening',r,box,w,h,raw[dat:dat+w*h]) if E.use_saved() else render(r['TR'],w,y2-y)
        data=tile(pix,w,y2-y)
        assert len(data)==(y2-y)*w and p%32==0
        old=raw[p:p+len(data)]
        assert data!=old and any(data)
        patched[name][p:p+len(data)]=data;changes+=1
    out=[]
    for name,(off,raw) in textures.items():
        dat,w,h=tex(raw);new=patched[name]
        assert new[:dat]==raw[:dat] and new[dat+w*h:]==raw[dat+w*h:]
        out.append((name,off+dat,bytes(new[dat:dat+w*h])))
    return out,changes
def filename(name):return 'opening_'+name.lower()+'.bin'
