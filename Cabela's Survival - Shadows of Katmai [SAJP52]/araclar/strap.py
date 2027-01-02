"""Native CMPR Wii controller safety notices; preserve source art bytes."""
import csv,hashlib,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from funlabs import ROOT
SHA={'A':'7dc1b82fa101065f591f54f6df12269d56acd0312c16bb9efbc7fde47a54b048',
     'B':'260c1238952c2aad015b1c076bf2937cb1b128750acbafc04ef565bffd3db1da'}
def rows(root):
 with (root/'ceviri/strap.csv').open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def names(t):
 return [rf'TEXTURES\WII\!STRAP{t}_{v}.GCT' for v in ('ENGLISH','US')]
def sha(b):return hashlib.sha256(b).hexdigest()
def off(x,y):return 64+((y//8)*80+x//8)*32+((y%8)//4*2+x%8//4)*8
def rgb(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def rgb565(c):return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def patch(raw,rs,capture=None):
 assert raw[:4]==b'MIPh' and raw[32:44]==bytes.fromhex('47435420028001e0000effff') and len(raw)==153664
 dest=bytearray(raw)
 for r in rs:
  x,y,X,Y=map(int,r['roi'].split(','));assert all(v%4==0 for v in (x,y,X,Y))
  if capture is None:
   from font_varliklari import strap_input
   im=strap_input(raw,r)
  else:
   im=Image.new('L',(X-x,Y-y));dr=ImageDraw.Draw(im);font=ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf' if r['font']=='bold' else r'C:\Windows\Fonts\arial.ttf',int(r['size']))
   for j,line in enumerate(r['TR'].split('|')):
    pos=(2,2+j*int(r['spacing']));bb=dr.textbbox(pos,line,font=font,anchor='lt')
    assert 0<=bb[0]<bb[2]<=im.width and 0<=bb[1]<bb[3]<=im.height,bb
    dr.text(pos,line,font=font,fill=255,anchor='lt')
   capture(r,im)
  fg=rgb565(tuple(bytes.fromhex(r['rgb'])))
  # CMPR block endpoints white / native notice ink. White background is exact.
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    i=off(xx,yy);v=0
    for j in range(16):
     a=im.getpixel((xx-x+j%4,yy-y+j//4))
     code=min(range(4),key=lambda k:abs((0,255,85,170)[k]-a));v=(v<<2)|code
    if v==0:
     c0,c1,oldflags=struct.unpack_from('>HHI',raw,i)
     # Leave native all-white blocks untouched when new text does not occupy them.
     if (c0==65535 and oldflags==0) or (c1==65535 and oldflags==0x55555555) or (c0==c1==65535):
      continue
    dest[i:i+8]=struct.pack('>HHI',65535,fg,v)
 return bytes(dest)
def zapper(arc):
 """Wii Zapper uyarıları (4 düzen); ortak çizici araclar/kayis_ciz.py."""
 import sys
 sys.path.insert(0,str(ROOT.parent/'araclar'))
 import gorsel_metin as g
 from kayis_ciz import ciz,ZAPPER,DUZ,KALIN,GRI,KIRMIZI,MAVI
 def kutu(r,font,renk,*satirlar):return (r,font,[[(m,renk)] for m in satirlar])
 baslik,alt=ZAPPER[0],ZAPPER[2]
 sok=('Wii Kumandasını',"Wii Zapper'a",'tam olarak yerleştirin.')
 nunchuk=('Nunchuk kullanırken','bilek kayışını','bağlantı kancasından','geçirin.')
 duzen={r'ZAP_BH\{}\!ZAP_BH':ZAPPER,
  r'ZAP_EX_BH\{}\!ZAP_EX_BHA':[kutu((412,148,598,220),DUZ,KIRMIZI,*sok),kutu((412,239,598,337),DUZ,GRI,*nunchuk),alt],
  r'ZAP_EX_BH\{}\!ZAP_EX_BHB':[kutu((322,279,598,331),DUZ,GRI,'Oynarken etrafınızda','yeterli boş alan bırakın.'),alt],
  r'ZAP_SH\{}\!ZAP_SH':[baslik,kutu((369,155,598,207),DUZ,KIRMIZI,'Wii Kumandasını Wii Zapper\'a',"tam olarak yerleştirin."),
   kutu((369,246,598,322),DUZ,GRI,'Nunchuk kullanırken bilek',"kayışını bağlantı",'kancasından geçirin.'),
   kutu((42,382,598,434),KALIN,MAVI,'Bilek kayışını takıp sıkın.',"Wii Zapper ve Nunchuk'u sıkıca tutun ve bırakmayın.")]}
 out={}
 for ad,kutular in duzen.items():
  ns=['TEXTURES\\WII\\'+ad.format(b)+'_ENGLISH.GCT' for b in ('EU','US')]
  src=arc.read(ns[0]);assert len(src)==153664 and arc.read(ns[1])==src
  im=g.ac(src[64:],640,480,14,None).convert('RGBA');maske=Image.new('L',im.size)
  for k in kutular:
   ciz(im,1.0,k);maske.paste(255,tuple(k[0]))
  b=src[:64]+g.kodla(im,src[64:],14,None,maske)
  for n in ns:out[n]=b
 return out
def build_strap(root,arc):
 rr=rows(root);assert len(rr)==4
 out={}
 for t in ('A','B'):
  ns=names(t);src=arc.read(ns[0]);assert sha(src)==SHA[t] and arc.read(ns[1])==src
  b=patch(src,[r for r in rr if r['screen']==t])
  for n in ns:out[n]=b
 out.update(zapper(arc))
 return out
