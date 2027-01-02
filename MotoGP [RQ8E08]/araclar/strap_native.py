"""Native GFXPAK RGBA8 safety screen text strips, original artwork preserved."""
import csv,hashlib,struct
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image,ImageDraw,ImageFont
from format import ROOT,S
SOURCE=S.parent/'dot_gfxpak/files/GFXPAK.MIX'
SHA='e9229fc74fd82f117d37d6114b11b0ed8a6754acb2ec971bc550816180e667e3'
SCREENS={3:'d09c1a7d87e34b35e858052750663faa0d530ab9aef7f33681cff81d507f051e',15:'bd21779eb6220447ab720caba0470da23d507ea6420172cdc4175960f6450a3c',31:'d09c1a7d87e34b35e858052750663faa0d530ab9aef7f33681cff81d507f051e',55:'bd21779eb6220447ab720caba0470da23d507ea6420172cdc4175960f6450a3c'}
W,H,PIX=640,480,108
def sha(b):return hashlib.sha256(b).hexdigest()
def directory(b):
 n,o=struct.unpack_from('>II',b,4);assert n==1301
 for i in range(n):
  sz=struct.unpack_from('>I',b,o)[0];a=o+4+sz
  pos,l,raw=struct.unpack_from('>III',b,a);assert pos+l<=len(b) and l==raw
  yield pos,l
  o=a+21
 assert o==len(b)
def offset(x,y):
 return PIX+((y//4)*(W//4)+x//4)*64+((y%4)*4+x%4)*2
def render(d,r,generated=False):
 assert len(d)==PIX+W*H*4 and d[44:48]==bytes.fromhex('0020af30')
 assert struct.unpack_from('>HHII',d,64)==(H,W,6,64)
 x0,y0,x1,y1=map(int,r['bbox'].split(','))
 if not generated:
  from strap_assets import load_mask
  img=load_mask(d,r)
 else:
  img=Image.new('RGBA',(x1-x0,y1-y0),'white');draw=ImageDraw.Draw(img)
  f=ImageFont.truetype('C:/Windows/Fonts/'+r['font'],int(r['size']))
  from fontTools.ttLib import TTFont
  cmap=TTFont('C:/Windows/Fonts/'+r['font']).getBestCmap()
  assert all(ord(c) in cmap for c in r['TR'] if c!='\n')
  for j,line in enumerate(r['TR'].split('\n')):
   q=f.getbbox(line);x=int(r['left'])-x0;y=int(r['top'])+j*int(r['line_height'])-y0
   assert x>=0 and y>=0 and x+q[2]-q[0]<=img.width and y+q[3]-q[1]<=img.height
   draw.text((x-q[0],y-q[1]),line,font=f,fill=tuple(map(int,r['color'].split(',')))+(255,))
 result=bytearray(d)
 for y in range(y0,y1):
  for x in range(x0,x1):
   rr,g,bb,a=img.getpixel((x-x0,y-y0));p=offset(x,y)
   result[p:p+2]=bytes((a,rr));result[p+32:p+34]=bytes((g,bb))
 start=PIX+(y0//4*4)*W*4;end=PIX+((y1+3)//4*4)*W*4
 assert result[:start]==d[:start] and result[end:]==d[end:] and result!=d
 return start,bytes(result[start:end])
def build_strap(check=False):
 b=SOURCE.read_bytes();assert sha(b)==SHA;entries=list(directory(b));rows=list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8')))
 assert len(rows)==3
 patch=ROOT/'yama/riivolution';out=patch/'RQ8E08/parts'
 if not check:out.mkdir(parents=True,exist_ok=True)
 nodes=[]
 for r in rows:
  target=[int(x) for x in r['targets'].split(';')];assert set(target)<=SCREENS.keys()
  values=[]
  for i in target:
   pos,n=entries[i];d=b[pos:pos+n];assert sha(d)==SCREENS[i];off,data=render(d,r);values.append(data)
   nodes.append((pos+off,len(data),'RQ8E08/parts/gfxpak_'+r['group']+'.bin'))
  assert all(x==values[0] for x in values)
  target_file=out/('gfxpak_'+r['group']+'.bin')
  if check:assert target_file.read_bytes()==values[0]
  else:target_file.write_bytes(values[0])
 return sorted(nodes)
def write_xml(patches,check=False):
 patch=ROOT/'yama/riivolution';base=patch/'RQ8E08/files'
 files=sorted(x.relative_to(base).as_posix() for x in base.rglob('*') if x.is_file())
 assert len(files)==9
 # HOME arşivleri özgün boyunda olmalı; büyütülen arşiv açılışta siyah ekrana yol açıyordu.
 # HomeButton2 csv dosyaları da açılışta siyah ekran veriyor (Dolphin), XML dışında kalır.
 files=[f for f in files if not (f.startswith("HomeMenuData/HomeButton2/") and f.endswith(".csv"))]
 lines=['<?xml version="1.0" encoding="UTF-8"?>','<wiidisc version="1" root="/riivolution">','  <id game="RQ8E" />','  <options>','    <section name="MotoGP 08 Türkçe Yama">','      <option name="Türkçe yama" id="tr_yama" default="1">','        <choice name="Açık"><patch id="tr_patch" /></choice>','      </option>','    </section>','  </options>','  <patch id="tr_patch">']
 for f in files:lines.append(f'    <file disc="/{escape(f)}" external="RQ8E08/files/{escape(f)}" />')
 for off,n,path in patches:lines.append(f'    <file disc="/GFXPAK.MIX" external="{path}" offset="0x{off:x}" length="0x{n:x}" resize="false" />')
 lines+=['  </patch>','</wiidisc>'];xml=patch/'RQ8E08.xml';data=('\n'.join(lines)+'\n').encode('utf-8')
 if xml.exists() and b'\r\n' in xml.read_bytes():data=data.replace(b'\n',b'\r\n')
 if check:assert xml.read_bytes()==data
 else:xml.write_bytes(data)
