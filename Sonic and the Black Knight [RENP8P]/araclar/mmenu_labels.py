"""Localize six main-menu labels in native CI8 RGB5A3 TXAG atlas."""
import csv,hashlib,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from knight_codec import B,DEFAULT,parse_one,pack_one,prsdec,prsenc
PATH='adv_main_menu_eng.one'
MEMBER='MAIN_MENU.TXD'
SOURCE='5ede962dce2eed5fee660c97fd34148dc706e2d8b32848be760cdcd6d9d5085d'
ATLAS='e0820dc8f9fd5860bdb4c037a11f4d3fb6db744b203c842b446a63a71264a9fa'
def sha(d): return hashlib.sha256(d).hexdigest()
def rows():
 with (B/'ceviri/mmenu_labels.csv').open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def render(d,use_assets=True):
 assert d[:4]==b'TXAG' and struct.unpack_from('>I',d,4)[0]&65535==14
 j=12+40*4;o,l=struct.unpack_from('>II',d,j-4)
 assert d[j+4:j+36].split(b'\0')[0]==b'MMENU_TEXT'
 b=d[o:o+l];assert sha(b)==ATLAS and b[24:32]==bytes.fromhex('0000280902000200')
 a=np.frombuffer(b[544:],np.uint8).reshape(128,64,4,8).transpose(0,2,1,3).reshape(512,512).copy()
 p=struct.unpack_from('>256H',b,32);lookup=np.array([239,241,243,245,247,249,251,255],dtype=np.uint8)
 assert all((p[k]&0xfff)==0xfff for k in lookup[:-1]) and p[255]==65535
 font=None if use_assets else ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf',32)
 for r in rows():
  x,y,X,Y=map(int,r['roi'].split(','));reg=a[y:Y,x:X]
  assert set(np.unique(reg))<=set(range(239,256))
  if use_assets:
   from grafik_varliklari import mm_region
   reg[:]=mm_region(b,a,r)
   continue
  im=Image.new('L',(450,90));dr=ImageDraw.Draw(im);dr.text((8,8),r['TR'],font=font,fill=255)
  im=im.crop(im.getbbox())
  # Preserve original sprite extent, no overlap; scale down horizontally if needed.
  hh=Y-y;ww=min(X-x,max(1,round(im.width*hh/im.height)))
  im=im.resize((ww,hh),Image.Resampling.LANCZOS)
  reg[:]=239;off=(X-x-ww)//2;reg[:,off:off+ww]=lookup[(np.asarray(im).astype(np.uint16)*7+127)//255]
 b2=b[:544]+a.reshape(128,4,64,8).transpose(0,2,1,3).tobytes()
 return d[:o]+b2+d[o+l:]
def build_mmenu(source=DEFAULT):
 raw=(source/PATH).read_bytes();assert sha(raw)==SOURCE
 out=[]
 for n,z,s in parse_one(raw):
  if n==MEMBER:
   d=render(prsdec(z,s));assert len(d)==s;z=prsenc(d)
  out.append((n,z,s))
 return {PATH:pack_one(out)}
