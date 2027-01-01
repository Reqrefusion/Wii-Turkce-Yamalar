"""Native Wii CMPR replacements for the two English safety graphics."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,struct,hashlib
NAME='/STRAP_E.GVRS;1'
SECTOR=2048
def rows(root):
    with (root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:
        out=list(csv.DictReader(f))
    for r in out:
        for k in ('tex','x0','y0','x1','y1','tx','ty'):r[k]=int(r[k])
    return out
def texinfo(d,i):
    assert d[:4]==b'\x00\x02\x00\x01' and len(d)==1048736
    off=struct.unpack_from('>I',d,4+i*4)[0]
    assert off in (96,524416) and d[off:off+4]==b'GCIX'
    g=off+8+struct.unpack_from('<I',d,off+4)[0]
    assert d[g:g+4]==b'GVRT' and d[g+11]==14
    w,h=struct.unpack_from('>HH',d,g+12)
    assert (w,h)==(1024,1024) and struct.unpack_from('<I',d,g+4)[0]==524296
    return g+16,w,h
def rgb(v):return ((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31)
def palette(c0,c1):
    a,b=rgb(c0),rgb(c1)
    if c0>c1:
        return [a,b,tuple((2*x+y)//3 for x,y in zip(a,b)),tuple((x+2*y)//3 for x,y in zip(a,b))]
    return [a,b,tuple((x+y)//2 for x,y in zip(a,b)),None]
def decode(b):
    c0,c1,ix=struct.unpack('>HHI',b)
    p=palette(c0,c1)
    return [p[ix>>(30-2*k)&3] for k in range(16)]
def pos(start,width,x,y):
    return start+32*((y//8)*(width//8)+x//8)+8*(2*((y%8)//4)+(x%8)//4)
def _render_reference(r):
    width,height=r['x1']-r['x0'],r['y1']-r['y0']
    im=Image.new('L',(width,height),0);dr=ImageDraw.Draw(im)
    x,y=r['tx']-r['x0'],r['ty']-r['y0'];blue=r['kind']=='blue'
    lines=r['TR'].splitlines();assert len(lines)==2
    fontfile=Path('C:/Windows/Fonts')/('arialbd.ttf' if blue else 'arial.ttf')
    for sz in range(23 if blue else 21,14,-1):
        font=ImageFont.truetype(str(fontfile),sz)
        boxes=[font.getbbox(t,anchor='lt') for t in lines]
        step=26 if blue else 25
        if max(b[2] for b in boxes)+x<=width and y+step+boxes[1][3]<=height:
            break
    else:raise ValueError('text does not fit')
    for i,line in enumerate(lines):dr.text((x,y+i*step),line,fill=255,font=font,anchor='lt')
    assert im.getbbox() and im.getbbox()[2]<=width and im.getbbox()[3]<=height
    return im
def render(r):
    from native_work import strap_mask
    return strap_mask(r)

def build(d,rr):
    out=bytearray(d);used=set();count=0
    for r in rr:
        start,w,h=texinfo(d,r['tex'])
        assert hashlib.sha256(d[start:start+w*h//2]).hexdigest()==r['source_sha']
        x0,y0,x1,y1=[r[k] for k in ('x0','y0','x1','y1')]
        assert x0<x1<=w and y0<y1<=h and all(v%4==0 for v in (x0,y0,x1,y1))
        im=render(r);blue=r['kind']=='blue'
        fg=(0,170,213) if blue else (100,100,100)
        v=((fg[0]*31+127)//255)<<11|((fg[1]*63+127)//255)<<5|(fg[2]*31+127)//255
        p=palette(65535,v)
        for y in range(y0,y1,4):
            for x in range(x0,x1,4):
                a=pos(start,w,x,y);assert a not in used;used.add(a)
                before=d[a:a+8];pixels=decode(before)
                assert all(c is not None and ((c[1]>=c[0]-12 and c[2]>=c[1]-12) if blue else max(c)-min(c)<=22) for c in pixels)
                alpha=[im.getpixel((x-x0+k%4,y-y0+k//4)) for k in range(16)]
                if not any(alpha) and all(min(c)>=248 for c in pixels):continue
                inds=0
                for q in alpha:
                    rgb0=tuple((255*(255-q)+u*q)//255 for u in fg)
                    idx=min(range(4),key=lambda i:sum((a-b)**2 for a,b in zip(rgb0,p[i])))
                    inds=(inds<<2)|idx
                after=struct.pack('>HHI',65535,v,inds)
                if after!=before:out[a:a+8]=after;count+=1
    assert count>0
    return bytes(out),count
def sectors(source,target):
    assert len(source)==len(target)
    # All replacement bytes come from the native file and cover only sectors with differences.
    ranges=[]
    for a in range(0,len(source),SECTOR):
        b=min(a+SECTOR,len(source))
        if source[a:b]!=target[a:b]:
            assert b-a==SECTOR
            if ranges and ranges[-1][1]==a:ranges[-1]=(ranges[-1][0],b)
            else:ranges.append((a,b))
    return [(a,target[a:b]) for a,b in ranges]
