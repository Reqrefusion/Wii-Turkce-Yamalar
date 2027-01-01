"""Native CI8 Wii safety warnings: preserve palette, artwork and all indices outside verified text-only ROIs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,hashlib,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
PATH='Resource/System/WristStrap/strap_ENG.tpl'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R3RP8P/system/DATA/files'/PATH
SHA='c1fb97d2c0f551899232b4d0ccba28b566d03539aa7b440fbd4d07d0c6d47da8'
W,H=640,480
REGIONS={(0,'grey'):(264,220,584,280),(1,'grey'):(288,220,576,328),(0,'blue'):(32,363,608,440),(1,'blue'):(32,363,608,440)}
def textures(data):
    assert struct.unpack_from('>III',data)==(0x20af30,2,12) and len(data)==615584
    for i in range(2):
        a,b=struct.unpack_from('>II',data,12+8*i);assert (a,b)==((1088,28),(1124,40))[i]
        h,w,fmt,off=struct.unpack_from('>HHII',data,a);n,u,z,pfmt,poff=struct.unpack_from('>HBBII',data,b)
        assert (w,h,fmt,off,n,u,z,pfmt,poff)==(W,H,9,(1184,308384)[i],256,0,0,1,(64,576)[i])
        palette=np.array([((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31) for v, in struct.iter_unpack('>H',data[poff:poff+512])],dtype=np.int32)
        yield off,palette

def idx(x,y):return (((y//4)*(W//8)+x//8)*32)+(y%4)*8+x%8

def decode(data,i):
    off,palette=list(textures(data))[i];indices=np.frombuffer(data[off:off+W*H],dtype=np.uint8).reshape(H//4,W//8,4,8).transpose(0,2,1,3).reshape(H,W)
    return Image.fromarray(palette[indices].astype(np.uint8),'RGB')

def rows():return list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))

def patch(data,use_assets=True):
    assert hashlib.sha256(data).hexdigest()==SHA
    out=bytearray(data);rr=rows();ts=list(textures(data));assert len(rr)==4
    assert {(int(r['texture']),r['kind']):tuple(map(int,(r['x0'],r['y0'],r['x1'],r['y1']))) for r in rr}==REGIONS
    for r in rr:
        i=int(r['texture']);off,pal=ts[i];x0,y0,x1,y1=REGIONS[i,r['kind']];w,h=x1-x0,y1-y0
        old=np.array(decode(data,i).crop((x0,y0,x1,y1)),dtype=np.int32)
        if r['kind']=='grey': assert (old.max(axis=-1)-old.min(axis=-1)<=25).all()
        else:assert ((old[:,:,0]<=old[:,:,1]+12)&(old[:,:,1]<=old[:,:,2]+12)).all()
        if use_assets:
            from grafik_varliklari import strap_region
            new=strap_region(data,r)
            for y in range(y0,y1):
                for x in range(x0,x1):out[off+idx(x,y)]=int(new[y-y0,x-x0])
            continue
        fg=(90,90,90) if r['kind']=='grey' else (0,167,215)
        im=Image.new('RGB',(w,h),'white');draw=ImageDraw.Draw(im);lines=r['TR'].split('\n');assert len(lines)==len(r['EN'].split('\n'))
        face=Path('C:/Windows/Fonts')/('arial.ttf' if r['kind']=='grey' else 'arialbd.ttf')
        for size in range(23,13,-1):
            f=ImageFont.truetype(str(face),size);lh=size+2
            if max(f.getlength(t) for t in lines)<=w-20 and lh*len(lines)<=h-4:break
        assert size>=14 and max(f.getlength(t) for t in lines)<=w-20 and lh*len(lines)<=h-4
        for j,t in enumerate(lines):draw.text((10,2+j*lh-f.getbbox(t)[1]),t,font=f,fill=fg)
        pix=np.array(im,dtype=np.int32);colors,inverse=np.unique(pix.reshape(-1,3),axis=0,return_inverse=True)
        lookup=((colors[:,None,:]-pal[None,:,:])**2).sum(axis=2).argmin(axis=1);new=lookup[inverse].reshape(h,w)
        for y in range(y0,y1):
            for x in range(x0,x1):out[off+idx(x,y)]=int(new[y-y0,x-x0])
    assert len(out)==len(data);return bytes(out)
