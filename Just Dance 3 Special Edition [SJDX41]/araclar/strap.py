"""Native RGB5A3 safety-screen patch: overwrite only reviewed text pixel regions, preserve every other source word including padded columns."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,hashlib,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
PREFIX='logos/strap/noe/'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SJDX41/strap/DATA/files'/PREFIX
NAMES=('strap_en_169_0.tpl','strap_en_43_0.tpl','strap_en_MP_169_0.tpl','strap_en_MP_43_0.tpl')
SHA={
    'strap_en_169_0.tpl':'c03c9623f397b49b6eaadaec45f378cda1986e2535685adaef6f2fe1e66973e8',
    'strap_en_43_0.tpl':'1f289ff431da5aa6e1169c8fd3981b86b790b3c81675dbce466b67bf20c4576e',
    'strap_en_MP_169_0.tpl':'4d80360cad63f463e5ffd3e5d694f4933916d66d813e483fd8fc25fb18157845',
    'strap_en_MP_43_0.tpl':'0c6ecf11e35b034973fde97194425eed22e908451047a9c45cfd403b212733dd',
}
def rows():return list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
def dimensions(data):
    assert struct.unpack_from('>III',data)==(0x20af30,1,12) and struct.unpack_from('>II',data,12)==(20,0)
    h,w,fmt,off=struct.unpack_from('>HHII',data,20);pw=(w+3)//4*4
    assert h==480 and w in (640,854) and fmt==5 and off==64 and len(data)==off+pw*h*2
    return h,w,pw,off

def words(data):
    h,w,pw,off=dimensions(data)
    return np.frombuffer(data[off:],dtype='>u2').reshape(h//4,pw//4,4,4).transpose(0,2,1,3).reshape(h,pw).copy()

def decode(data):
    h,w,pw,off=dimensions(data);a=words(data)[:,:w].astype(np.uint32);rgb=np.zeros((h,w,4),dtype=np.uint8);m=a&0x8000!=0
    for i,sh in enumerate((10,5,0)):rgb[:,:,i]=np.where(m,((a>>sh)&31)*255//31,((a>>(8-4*i))&15)*17)
    rgb[:,:,3]=np.where(m,255,((a>>12)&7)*255//7)
    return Image.fromarray(rgb)

def regions(name):
    dx=107 if '_169_' in name else 0
    return {'grey':(264+dx,220,584+dx,280),'blue':(32+dx,358 if '_MP_' in name else 363,608+dx,440)}

def patch(name,data):
    assert hashlib.sha256(data).hexdigest()==SHA[name];h,w,pw,off=dimensions(data);rr=[r for r in rows() if r['file']==name];assert len(rr)==2 and all(r['source_sha256']==SHA[name] for r in rr)
    assert {r['kind']:tuple(map(int,(r['x0'],r['y0'],r['x1'],r['y1']))) for r in rr}==regions(name)
    a=words(data);original=np.asarray(decode(data)).astype(np.int32)
    for r in rr:
        x0,y0,x1,y1=regions(name)[r['kind']];ww,hh=x1-x0,y1-y0;pix=original[y0:y1,x0:x1];assert (pix[:,:,3]==255).all();pix=pix[:,:,:3]
        if r['kind']=='grey':assert (pix.max(axis=-1)-pix.min(axis=-1)<=25).all()
        else:assert ((pix[:,:,0]<=pix[:,:,1]+12)&(pix[:,:,1]<=pix[:,:,2]+12)).all()
        from native_varliklar import strap as saved_strap
        mask,rmeta=saved_strap(data,r['kind']);assert rmeta['box']==[x0,y0,x1,y1] and mask.shape==(hh,ww)
        a[y0:y1,x0:x1]=mask
    out=data[:off]+a.reshape(h//4,4,pw//4,4).transpose(0,2,1,3).astype('>u2').tobytes();assert len(out)==len(data);return out

def build(files):
    rr=rows();assert len(rr)==8 and {r['file'] for r in rr}==set(NAMES)
    for name in NAMES:
        old=(SOURCE/name).read_bytes();new=patch(name,old);dst=files/PREFIX/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new)
    return [PREFIX+n for n in NAMES]
