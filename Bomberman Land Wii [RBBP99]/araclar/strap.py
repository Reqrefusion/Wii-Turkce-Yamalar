"""Verified source CMPR safety warnings: text-only tile replacement with unchanged illustration and native texture headers."""
from pathlib import Path
import csv,struct,hashlib
from PIL import Image,ImageDraw,ImageFont
import atlas_incele as atlas
ROOT=Path(__file__).resolve().parents[1]
SOURCE_HASH='cc3379ed6723db8b810e3a48ea7eba14e2f574e4a53628f323fcd80c49a085ac'
TEXTURE_HASHES=('1e44ed3dd5483ba5ee4fab8dc54d621c654dbbaccf0b9c61fb2f642cc8795659','366d86f957e8697ab8e08af4e907233d91d504d8305b2c1c7f29432596d8abb2')
def rgb565(v):
    return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def pal(a,b):
    aa,bb=rgb565(a),rgb565(b)
    return [aa,bb,tuple((2*u+v)//3 for u,v in zip(aa,bb)),tuple((u+2*v)//3 for u,v in zip(aa,bb))] if a>b else [aa,bb,tuple((u+v)//2 for u,v in zip(aa,bb)),None]
def tiledecode(d):
    out=Image.new('RGB',(8,8))
    for i,(dy,dx) in enumerate(((0,0),(0,4),(4,0),(4,4))):
        p=8*i;a,b=struct.unpack_from('>HH',d,p);pl=pal(a,b)
        for y in range(4):
            for x in range(4):
                c=pl[(d[p+4+y]>>(6-2*x))&3];assert c is not None
                out.putpixel((dx+x,dy+y),c)
    return out
def word(c):
    return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def tileencode(im,fg):
    out=bytearray()
    a,b=65535,word(fg);pl=pal(a,b)
    for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
        out+=struct.pack('>HH',a,b)
        for y in range(4):
            v=0
            for x in range(4):
                c=im.getpixel((dx+x,dy+y));v=v*4+min(range(4),key=lambda j:sum((c[k]-pl[j][k])**2 for k in range(3)))
            out.append(v)
    return bytes(out)

def rowlist():
    return list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
def patch_strap(raw):
    from sdk_assets import strap_apply
    return strap_apply(raw)

def patch_strap_procedural(raw):
    assert hashlib.sha256(raw).hexdigest()==SOURCE_HASH
    out=bytearray(raw);textures=list(atlas.tpl(raw));assert len(textures)==2
    rows=rowlist();assert len(rows)==4
    for r in rows:
        i=int(r['texture']);o,k,w,h,fmt,off,payload,pal_,pt=textures[i];assert (o,k,w,h,fmt)==(128,i,640,480,14) and hashlib.sha256(payload).hexdigest()==TEXTURE_HASHES[i]
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));assert not any(n%8 for n in (x0,y0,x1,y1))
        fg=(90,90,90) if r['kind']=='grey' else (0,167,215)
        for y in range(y0,y1,8):
            for x in range(x0,x1,8):
                pos=off+((y//8)*(w//8)+x//8)*32
                for R,G,B in tiledecode(raw[pos:pos+32]).get_flattened_data():
                    assert max(R,G,B)-min(R,G,B)<=25 if r['kind']=='grey' else R<=G+12 and G<=B+12
        im=Image.new('RGB',(x1-x0,y1-y0),'white');draw=ImageDraw.Draw(im);lines=r['TR'].split('\n');assert len(lines)==len(r['EN'].split('\n'))
        face=Path('C:/Windows/Fonts')/('arial.ttf' if r['kind']=='grey' else 'arialbd.ttf')
        for size in range(23,13,-1):
            f=ImageFont.truetype(str(face),size);lh=size+2
            if max(f.getlength(t) for t in lines)<=im.width-4 and lh*len(lines)<=im.height-2:break
        assert size>=14 and max(f.getlength(t) for t in lines)<=im.width-4 and lh*len(lines)<=im.height-2
        for j,t in enumerate(lines):draw.text((2,1+j*lh-f.getbbox(t)[1]),t,font=f,fill=fg)
        for y in range(y0,y1,8):
            for x in range(x0,x1,8):
                pos=off+((y//8)*(w//8)+x//8)*32
                out[pos:pos+32]=tileencode(im.crop((x-x0,y-y0,x-x0+8,y-y0+8)),fg)
    return bytes(out)
