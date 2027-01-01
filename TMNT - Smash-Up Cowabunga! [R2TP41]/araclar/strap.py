"""Native CMPR (GX format 14) text-only STRAP.PAC overlay for TMNT R2TP41."""
import csv,hashlib,struct,io
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from pac_codec import decode,u8,tree,codes,Writer
ROOT=Path(__file__).resolve().parents[1]
SRC=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\R2TP41\strap\files')
PATHS=('menu/0/STRAP.PAC','menu/1/STRAP.PAC')
SOURCE_SHA='3d5b8b7af6d06904f5fc6bd411aa7368799baa92014fb2ec5f232c3819ac07b9'
INNER='/STRAP/STRAP.arc'
def sha(b):return hashlib.sha256(b).hexdigest()
def tex(b):
    assert struct.unpack_from('>III',b)==(0x20af30,1,12)
    ptr,pal=struct.unpack_from('>II',b,12);assert ptr==20 and pal==0
    h,w,f,o=struct.unpack_from('>HHII',b,ptr);assert (w,h,f,o)==(832,456,14,64) and len(b)==o+w*h//2
    return w,h,o
def loc(w,o,x,y):return o+((y//8)*((w+7)//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8
def block(d):
    c,z,ix=struct.unpack('>HHI',d)
    cv=lambda v:((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31,255)
    a,b=cv(c),cv(z);mix=lambda p,q,n,m:tuple((u*n+v*(m-n))//m for u,v in zip(p,q))
    pal=[a,b,mix(a,b,2,3),mix(b,a,2,3)] if c>z else [a,b,mix(a,b,1,2),(0,0,0,0)]
    return [pal[(ix>>(30-2*k))&3] for k in range(16)]
def preview(d,q):
    w,h,o=tex(d);a=np.empty((h,w,4),np.uint8)
    for y in range(0,h,4):
        for x in range(0,w,4):
            k=loc(w,o,x,y);a[y:y+4,x:x+4]=np.array(block(d[k:k+8]),np.uint8).reshape(4,4,4)
    Image.fromarray(a).save(q)
def patch_tpl(raw,rows):
    w,h,o=tex(raw);out=bytearray(raw)
    for r in rows:
        assert sha(raw)==r['source_sha']
        x,y,X,Y=map(int,r['roi'].split(','));assert 0<=x<X<=w and 0<=y<Y<=h and not any(v%4 for v in (x,y,X,Y))
        cyan=r['style']=='cyan';assert r['style'] in ('gray','cyan')
        pixels=[c for j in range(y,Y,4) for i in range(x,X,4) for c in block(raw[loc(w,o,i,j):loc(w,o,i,j)+8])]
        assert sum(c==(255,255,255,255) for c in pixels)>len(pixels)*.65
        assert all(a==255 and (rr<=g+8<=b+16 if cyan else max(rr,g,b)-min(rr,g,b)<=12) for rr,g,b,a in pixels)
        from native_work import image
        def make():
            im=Image.new('RGBA',(X-x,Y-y),'white');draw=ImageDraw.Draw(im)
            size=int(r['size']);spacing=int(r['spacing']);font=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if cyan else 'arial.ttf'),size)
            for i,line in enumerate(r['TR'].split('|')):
                pos=(2,2+i*spacing);b=draw.textbbox(pos,line,font=font,anchor='lt');assert 0<=b[0]<b[2]<=im.width and 0<=b[1]<b[3]<=im.height
                draw.text(pos,line,font=font,fill=(0,166,216,255) if cyan else (95,95,95,255),anchor='lt')
            return im,{}
        im,_=image('strap',dict(r),make)
        stream=io.BytesIO();im.save(stream,format='DDS',pixel_format='DXT1');dds=stream.getvalue();assert dds[84:88]==b'DXT1' and len(dds)==128+im.width*im.height//2
        for j in range(y,Y,4):
            for i in range(x,X,4):
                p=128+(((j-y)//4)*(im.width//4)+(i-x)//4)*8
                c,z,ix=struct.unpack_from('<HHI',dds,p);ix2=sum(((ix>>(2*k))&3)<<(30-2*k) for k in range(16))
                q=loc(w,o,i,j);out[q:q+8]=struct.pack('>HHI',c,z,ix2)
    return bytes(out)
def encode_partial(raw,template):
    # STRAP has all 256 literal symbols but a deliberately incomplete length/distance table.
    # Select only source-codebook symbols and fall back to literals, never invent a code.
    t,p=tree(template,4,9);z,p=tree(template,p,5);a=dict(codes(t,9));dist=dict(codes(z,5));assert set(range(256))<=set(a)
    w=Writer(bytearray(b'\x40'+len(raw).to_bytes(3,'little')+template[4:p]));last={};i=0;n=len(raw)
    while i<n:
        best=None
        if i+2<n:
            key=raw[i:i+3]
            for k in last.get(key,()):
                dd=i-k;v=dd-1;dc=v.bit_length()
                if dc not in dist:continue
                lo=3;hi=min(n-i,258)
                while lo<hi:
                    mid=(lo+hi+1)//2
                    if raw[k:k+mid]==raw[i:i+mid]:lo=mid
                    else:hi=mid-1
                while lo>=3 and lo+253 not in a:lo-=1
                if lo<3:continue
                nbit=max(dc-1,0);cost=a[lo+253][1]+dist[dc][1]+nbit
                gain=sum(a[x][1] for x in raw[i:i+lo])-cost
                if gain>0 and (best is None or gain>best[0]):best=(gain,lo,dc,v,nbit)
        if best:
            _,step,dc,v,nbit=best;w.put(*a[step+253]);w.put(*dist[dc])
            if nbit:w.put(v&((1<<nbit)-1),nbit)
        else:step=1;w.put(*a[raw[i]])
        for j in range(i,min(i+step,n-2)):
            key=raw[j:j+3];last[key]=(j,*last.get(key,())[:3])
        i+=step
    return w.finish()
def build_strap(source=SRC,preview_dir=None):
    src=[(source/p).read_bytes() for p in PATHS]
    assert src[0]==src[1] and sha(src[0])==SOURCE_SHA
    raw=decode(src[0]);off,n=u8(raw)[INNER];inner=raw[off:off+n];d=bytearray(raw)
    groups={}
    with (ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):groups.setdefault(r['member'],[]).append(r)
    assert len(groups)==2 and all(len(x)==2 for x in groups.values())
    for p,rs in groups.items():
        a,z=u8(inner)[p];old=inner[a:a+z];new=patch_tpl(old,rs);assert len(old)==len(new)
        d[off+a:off+a+z]=new
        if preview_dir:preview(new,Path(preview_dir)/(p.split('/')[-1]+'.tr.png'))
    out=encode_partial(bytes(d),src[0]);assert decode(out)==bytes(d)
    return dict.fromkeys(PATHS,out)

