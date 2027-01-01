"""Patch standalone Wii safety TPL CMPR text blocks only; exact source hash aliases."""
import csv,hashlib,io,os,struct
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFont
def sha(b):return hashlib.sha256(b).hexdigest()
def entries(b):
    magic,n,t=struct.unpack_from('>III',b);assert (magic,n,t)==(0x20af30,2,12)
    out=[]
    for i in range(n):
        ptr,pal=struct.unpack_from('>II',b,t+8*i);h,w,fmt,o=struct.unpack_from('>HHII',b,ptr)
        assert h==480 and w in (640,853) and fmt==14 and pal==0
        out.append((w,h,o))
    return out
def loc(w,o,x,y):return o+((y//8)*((w+7)//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8
def decode_block(b):
    c,d,ix=struct.unpack('>HHI',b)
    cv=lambda v:((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31,255)
    a,z=cv(c),cv(d)
    mix=lambda p,q,n,m:tuple((u*n+v*(m-n))//m for u,v in zip(p,q))
    pal=[a,z,mix(a,z,2,3),mix(z,a,2,3)] if c>d else [a,z,mix(a,z,1,2),(0,0,0,0)]
    return [pal[(ix>>(30-2*k))&3] for k in range(16)]
def patch(raw,rows,root=None,generated=False):
    if not generated:
        from ui_assets import strap_apply
        return strap_apply(raw,rows,root)
    out=bytearray(raw);tt=entries(raw)
    for r in rows:
        w,h,o=tt[int(r['texture'])];x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
        assert 0<=x0<x1<=w and 0<=y0<y1<=h and not any(k%4 for k in (x0,y0,x1,y1))
        cyan=r['style']=='cyan';assert r['style'] in ('gray','cyan')
        pixels=[c for y in range(y0,y1,4) for x in range(x0,x1,4) for c in decode_block(raw[loc(w,o,x,y):loc(w,o,x,y)+8])]
        assert sum(c==(255,255,255,255) for c in pixels)>len(pixels)*.65
        assert all(a==255 and (red<=g+8<=b+16 if cyan else max(red,g,b)-min(red,g,b)<=12) for red,g,b,a in pixels)
        im=Image.new('RGBA',(x1-x0,y1-y0),'white');d=ImageDraw.Draw(im)
        fontpath=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf' if cyan else 'arial.ttf');lines=r['TR'].splitlines()
        for size in range(24 if cyan else 22,15,-1):
            font=ImageFont.truetype(fontpath,size);lh=size+2
            if max(font.getlength(t) for t in lines)<=im.width-4 and lh*len(lines)<=im.height:break
        assert size>=18
        yy=(im.height-lh*len(lines))//2;color=(0,166,216,255) if cyan else (95,95,95,255)
        for t in lines:d.text((2,yy-font.getbbox(t)[1]),t,font=font,fill=color);yy+=lh
        bio=io.BytesIO();im.save(bio,format='DDS',pixel_format='DXT1');dds=bio.getvalue()
        assert dds[84:88]==b'DXT1' and len(dds)==128+im.width*im.height//2
        for y in range(y0,y1,4):
            for x in range(x0,x1,4):
                j=128+(((y-y0)//4)*(im.width//4)+(x-x0)//4)*8
                c,z,ix=struct.unpack_from('<HHI',dds,j);rev=sum(((ix>>(2*k))&3)<<(30-2*k) for k in range(16))
                p=loc(w,o,x,y);out[p:p+8]=struct.pack('>HHI',c,z,rev)
    return bytes(out)
def build_strap(root,source):
    by=defaultdict(list)
    for r in csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')):by[r['file']].append(r)
    assert len(by)==4 and all(len(v)==4 for v in by.values())
    result={};cache={}
    for name,rows in by.items():
        path='files/strap/'+name;raw=(source/path).read_bytes();h=sha(raw)
        assert all(h==r['sha'] for r in rows)
        result[path]=cache.setdefault(h,patch(raw,rows,root=root))
        if '_us' not in name:
            alias=path.replace('.tpl','_eu.tpl');assert (source/alias).read_bytes()==raw
            result[alias]=result[path]
    return result
