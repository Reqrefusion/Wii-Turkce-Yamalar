"""DiRT 2 native CMPR safety graphics: alter text-only eight-pixel tiles."""
import csv,struct,hashlib
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from dirt_codec import ROOT,SOURCE,chunks
TARGET='UI/wiistrap_EN.dat'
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
    return list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf8',newline='')))
def build_strap(root):
    a=(SOURCE/'wiistrap_EN.dat').read_bytes();assert len(chunks(a))==1 and chunks(a)[0][0]==b'PTEX'
    src=chunks(a)[0][1];out=bytearray(a)
    for r in rowlist():
        i=int(r['texture']);key,fmt,w,h,pw,ph,o,fx,fy,z=struct.unpack_from('>II4H4I',src,12+32*i)
        assert fmt==0 and (w,h)==(pw,ph)==(640,360) and f'{key:08x}'==r['hash'] and hashlib.sha256(src[o:o+w*h//2]).hexdigest()==r['sha256']
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));assert not any(n%8 for n in (x0,y0,x1,y1))
        fg=(90,90,90) if r['kind']=='grey' else (0,167,215)
        for yy in range(y0,y1,8):
            for xx in range(x0,x1,8):
                k=o+((yy//8)*(w//8)+xx//8)*32
                for R,G,B in tiledecode(src[k:k+32]).get_flattened_data():
                    assert max(R,G,B)-min(R,G,B)<=25 if r['kind']=='grey' else R<=G+12 and G<=B+12
        from native_system import cmpr_image
        im=cmpr_image('strap',r,(key,fmt,w,h,pw,ph,o,fx,fy,z),src[o:o+z])
        for yy in range(y0,y1,8):
            for xx in range(x0,x1,8):
                k=16+o+((yy//8)*(w//8)+xx//8)*32
                out[k:k+32]=tileencode(im.crop((xx-x0,yy-y0,xx-x0+8,yy-y0+8)),fg)
    dest=root/'R69P36/files'/TARGET;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(out)
    return TARGET
