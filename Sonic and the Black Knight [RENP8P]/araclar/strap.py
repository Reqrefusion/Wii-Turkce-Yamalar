"""Localize only visible native RGB565 CI8 warning text in RENP8P."""
import csv,hashlib,struct
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import numpy as np
from knight_codec import B,DEFAULT,parse_one,pack_one,prsdec,prsenc
PATHS=('adv_strap_eng.one','adv_strap_us_eng.one')
SOURCE_SHA='d18b7f8ba21aadd3c7fb567dc150d76f2e55965fca76809194155ff2a1b4511b'
FONTS={'regular':Path(r'C:\Windows\Fonts\arial.ttf'),'bold':Path(r'C:\Windows\Fonts\arialbd.ttf')}
def rgb(w):
    return ((w>>11)*255//31,((w>>5)&63)*255//63,(w&31)*255//31)
def sha(d): return hashlib.sha256(d).hexdigest()
def unpack_gvr(b):
    assert b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[24:28]==bytes.fromhex('00001809')
    w,h=struct.unpack_from('>HH',b,28)
    assert (w,h)==(1024,512) and len(b)==544+w*h
    pal=np.array([rgb(p) for p in struct.unpack_from('>256H',b,32)],dtype=np.int32)
    a=np.frombuffer(b[544:],np.uint8).reshape(h//4,w//8,4,8).transpose(0,2,1,3).reshape(h,w).copy()
    return pal,a
def pack_gvr(b,a):
    h,w=a.shape
    return b[:544]+a.reshape(h//4,4,w//8,8).transpose(0,2,1,3).tobytes()
def rows():
    with (B/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def patch_gvr(b,rs,use_assets=True):
    pal,a=unpack_gvr(b)
    for r in rs:
        assert r['source_sha']==sha(b)
        x,y,X,Y=map(int,r['roi'].split(','))
        reg=a[y:Y,x:X]
        if use_assets:
            from grafik_varliklari import strap_region
            reg[:]=strap_region(b,r)
            continue
        used=np.unique(reg)
        assert 255 in used and len(used)>20
        mask=Image.new('L',(X-x,Y-y));f=ImageFont.truetype(str(FONTS[r['font']]),int(r['size']));d=ImageDraw.Draw(mask)
        for i,line in enumerate(r['TR'].split('|')):
            pos=(2,2+i*int(r['spacing']));box=d.textbbox(pos,line,font=f,anchor='lt')
            assert 0<=box[0]<box[2]<=mask.width and 0<=box[1]<box[3]<=mask.height
            d.text(pos,line,font=f,fill=255,anchor='lt')
        fg=np.array(rgb(int(r['rgb565'],16)),dtype=np.int32);bg=pal[255]
        alpha=np.arange(256,dtype=np.int32).reshape(256,1)
        colors=(alpha*fg+(255-alpha)*bg+127)//255
        lookup=used[np.argmin(((colors[:,None]-pal[used][None,:])**2).sum(axis=2),axis=1)];lookup[0]=255
        reg[:]=lookup[np.asarray(mask)]
    return pack_gvr(b,a)
def build_strap(source=DEFAULT,preview=None):
    groups={}
    for r in rows():groups.setdefault(r['member'],[]).append(r)
    assert set(groups)=={'STRAPA.GVR','STRAPB.GVR'} and all(len(x)==2 for x in groups.values())
    raws=[(source/p).read_bytes() for p in PATHS]
    assert all(sha(d)==SOURCE_SHA for d in raws) and raws[0]==raws[1]
    entries=parse_one(raws[0]);assert pack_one(entries)==raws[0]
    patched=[]
    for name,z,n in entries:
        b=prsdec(z,n);p=patch_gvr(b,groups[name]);assert len(p)==n
        if preview:
            pal,a=unpack_gvr(p);Image.fromarray(pal[a].astype(np.uint8)).save(Path(preview)/(name+'.tr.png'))
        patched.append((name,prsenc(p),n))
    out=pack_one(patched)
    return dict.fromkeys(PATHS,out)

