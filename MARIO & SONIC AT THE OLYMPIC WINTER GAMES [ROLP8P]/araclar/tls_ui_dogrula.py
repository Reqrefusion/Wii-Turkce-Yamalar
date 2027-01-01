"""Independent per-native-pixel validator for English TLS graphic labels."""
import struct,csv,hashlib
from collections import defaultdict
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P/tls_1230/DATA/files'
EXPECTED={'csd/textures/commonPauseus.tls':8,'csd/textures/commonTimingus.tls':5,'csd/textures/nowloadingus.tls':1,'csd/textures/commonGradeus.tls':5}
def rows(root):
 d=defaultdict(list)
 with (root/'ceviri/tls_ui.csv').open(encoding='utf-8-sig',newline='') as f:
  for row in csv.DictReader(f):d[row['path']].append(row)
 assert {k:len(v) for k,v in d.items()}==EXPECTED
 return d

def expected_grade(row,width,height):
 colors={
 'GOOD!':[(255,230,65)],'NICE!':[(255,123,172)],'GREAT!':[(255,41,32)],
 'PERFECT!':[(139,255,57),(230,255,57),(57,222,255),(123,65,255),(255,57,172),(255,65,90),(255,156,65)],
 'MISSED':[(131,131,131)]}[row['EN']]
 face=ImageFont.truetype('C:/Windows/Fonts/impact.ttf',120);text=row['TR']
 L,T,R,B=face.getbbox(text,stroke_width=18)
 im=Image.new('RGBA',(R-L+80,B-T+80));pen=ImageDraw.Draw(im);ox,oy=40-L,40-T
 for st,out in ((18,(16,41,49,255)),(7,'white')):
  pen.text((ox,oy),text,font=face,fill='white',stroke_width=st,stroke_fill=out)
 for j,letter in enumerate(text):
  pen.text((ox+face.getlength(text[:j]),oy),letter,font=face,fill=colors[j%len(colors)]+(255,))
 im=im.crop(im.getchannel('A').getbbox())
 factor=min(width/im.width,height/im.height)
 return im.resize((max(1,min(width,round(im.width*factor))),max(1,min(height,round(im.height*factor)))),Image.Resampling.LANCZOS)

def verify(path,src,new,rs):
 assert len(src)==len(new)
 magic,count,table=struct.unpack_from('>III',src,0);assert (magic,table)==(0x0020af30,12)
 allow=set();changed=0;seen=set()
 for r in rs:
  assert r['path']==path and hashlib.sha256(src).hexdigest()==r['source_sha256']
  idx,first,last=int(r['texture']),int(r['y0']),int(r['y1'])
  assert (idx,first,last) not in seen;seen.add((idx,first,last))
  head,pal=struct.unpack_from('>II',src,table+8*idx);h,w,fmt,base=struct.unpack_from('>HHII',src,head)
  assert not pal and fmt in (5,2) and 0<=first<last<=h
  unit=2 if fmt==5 else 1;block=(32//(4*unit));assert w%block==0 and h%4==0
  # Decode independently via ascending physical block order.
  coords={}
  for by in range(h//4):
   for bx in range(w//block):
    loc=base+(by*(w//block)+bx)*32
    for j in range(4*block):
     X=bx*block+j%block;Y=by*4+j//block
     if first<=Y<last:coords[X,Y-first]=loc+j*unit
  def alpha(d,off):
   n=int.from_bytes(d[off:off+unit],'big')
   if fmt==2:return (n>>4)*17
   if n&0x8000:return 255
   return (n>>12&7)*255//7
  active=[(x,y) for (x,y),off in coords.items() if alpha(src,off)]
  L=min(x for x,y in active);R=max(x for x,y in active)+1;T=min(y for x,y in active);B=max(y for x,y in active)+1
  # Independent glyph raster and native quantization, exact text content and extent.
  font=ImageFont.truetype('C:/Windows/Fonts/arialbi.ttf',120)
  stroke=12 if fmt==5 else 0
  a,b,c,d=font.getbbox(r['TR'],stroke_width=stroke);im=Image.new('RGBA',(c-a+80,d-b+80))
  ImageDraw.Draw(im).text((40-a,40-b),r['TR'],font=font,fill=(255,255,255,255),stroke_width=stroke,stroke_fill=(8,41,98,255))
  im=im.crop(im.getchannel('A').getbbox())
  factor=min((R-L)/im.width,(B-T)/im.height)
  nw=max(1,min(R-L,round(im.width*factor)));nh=max(1,min(B-T,round(im.height*factor)))
  im=im.resize((nw,nh),Image.Resampling.LANCZOS)
  if path.endswith('/commonGradeus.tls'):
   assert fmt==5 and idx==0
   im=expected_grade(r,R-L,B-T);nw,nh=im.size
  xpos=R-nw if fmt==2 else (L+R-nw)//2;ypos=(T+B-nh)//2
  assert L<=xpos and xpos+nw<=R and T<=ypos and ypos+nh<=B
  for y in range(T,B):
   for x in range(L,R):
    at=coords[x,y];assert not any(at+k in allow for k in range(unit));allow.update(range(at,at+unit))
    red,green,blue,A=im.getpixel((x-xpos,y-ypos)) if xpos<=x<xpos+nw and ypos<=y<ypos+nh else (0,0,0,0)
    if not alpha(src,at) and not A:expected=src[at:at+unit]
    elif fmt==2:expected=bytes([round(A*15/255)*16+round(red*15/255)])
    elif A>=250:expected=(32768+round(red*31/255)*1024+round(green*31/255)*32+round(blue*31/255)).to_bytes(2,'big')
    else:expected=(round(A*7/255)*4096+round(red*15/255)*256+round(green*15/255)*16+round(blue*15/255)).to_bytes(2,'big')
    assert new[at:at+unit]==expected,(path,idx,x,y)
    changed+=expected!=src[at:at+unit]
  assert any(alpha(new,off) for off in coords.values())
 assert all(i in allow or a==b for i,(a,b) in enumerate(zip(src,new)))
 assert changed>0
 return len(rs),changed
