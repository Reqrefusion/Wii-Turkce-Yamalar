"""Native RGB5A3 English wrist-strap warning; only two safe text regions, preserving color emphasis and illustrations."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,hashlib,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
PATH='HomeButton2/wii-strap.tpl'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RKMP5D/strap/DATA/files'/PATH
SHA='51c2fd7b15fa48a0459453740ab2b21aedafd102afc1f664c31380b9bd802895'
REGIONS={'blue':(112,84,656,144),'grey_red':(384,368,696,472)}
def rows():return list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
def dimensions(data):
    assert struct.unpack_from('>III',data)==(0x20af30,1,12) and struct.unpack_from('>II',data,12)==(20,0)
    h,w,fmt,off=struct.unpack_from('>HHII',data,20);pw=(w+3)//4*4
    assert h==512 and w==768 and fmt==5 and off==64 and len(data)==off+pw*h*2
    return h,w,pw,off

def words(data):
    h,w,pw,off=dimensions(data)
    return np.frombuffer(data[off:],dtype='>u2').reshape(h//4,pw//4,4,4).transpose(0,2,1,3).reshape(h,pw).copy()

def decode(data):
    h,w,pw,off=dimensions(data);a=words(data)[:,:w].astype(np.uint32);rgb=np.zeros((h,w,4),dtype=np.uint8);m=a&0x8000!=0
    for i,sh in enumerate((10,5,0)):rgb[:,:,i]=np.where(m,((a>>sh)&31)*255//31,((a>>(8-4*i))&15)*17)
    rgb[:,:,3]=np.where(m,255,((a>>12)&7)*255//7)
    return Image.fromarray(rgb)


def patch(data):
    from sdk_assets import strap_apply
    return strap_apply(data)

def patch_procedural(data):
    assert hashlib.sha256(data).hexdigest()==SHA;h,w,pw,off=dimensions(data);rr=rows();assert len(rr)==2
    assert {r['kind']:tuple(map(int,(r['x0'],r['y0'],r['x1'],r['y1']))) for r in rr}==REGIONS
    a=words(data);original=np.asarray(decode(data)).astype(np.int32)
    for r in rr:
        kind=r['kind'];x0,y0,x1,y1=REGIONS[kind];ww,hh=x1-x0,y1-y0;pix=original[y0:y1,x0:x1];assert (pix[:,:,3]==255).all();pix=pix[:,:,:3]
        if kind=='blue':assert ((pix[:,:,0]<=pix[:,:,1]+12)&(pix[:,:,1]<=pix[:,:,2]+12)).all()
        else:
            grey=pix.max(axis=-1)-pix.min(axis=-1)<=25;red=(pix[:,:,0]>=pix[:,:,1])&(pix[:,:,0]>=pix[:,:,2])&(abs(pix[:,:,1]-pix[:,:,2])<=40);assert (grey|red).all()
        fg=(0,167,215) if kind=='blue' else (115,115,115)
        im=Image.new('RGB',(ww,hh),'white');draw=ImageDraw.Draw(im);lines=r['TR'].split('\n');assert len(lines)==len(r['EN'].split('\n'))
        face=Path('C:/Windows/Fonts')/('arialbd.ttf' if kind=='blue' else 'arial.ttf')
        for size in range(28 if kind=='blue' else 23,13,-1):
            f=ImageFont.truetype(str(face),size);lh=size+2
            if max(f.getlength(t) for t in lines)<=ww-16 and lh*len(lines)<=hh-2:break
        assert size>=14 and max(f.getlength(t) for t in lines)<=ww-16 and lh*len(lines)<=hh-2
        for j,t in enumerate(lines):
            xx=8 if kind=='blue' else 6;yy=2+j*lh-f.getbbox(t)[1]
            if kind=='grey_red' and j==len(lines)-1:
                mark='bağlantı kancasından';assert t.startswith(mark);draw.text((xx,yy),mark,font=f,fill=(242,0,32));draw.text((xx+f.getlength(mark),yy),t[len(mark):],font=f,fill=fg)
            else:draw.text((xx,yy),t,font=f,fill=fg)
        v=np.array(im,dtype=np.uint32);v=(v*31+127)//255;a[y0:y1,x0:x1]=(0x8000|(v[:,:,0]<<10)|(v[:,:,1]<<5)|v[:,:,2]).astype('>u2')
    out=data[:off]+a.reshape(h//4,4,pw//4,4).transpose(0,2,1,3).astype('>u2').tobytes();assert len(out)==len(data);return out

def build(files):
    new=patch(SOURCE.read_bytes());dst=files/PATH;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new);return PATH
