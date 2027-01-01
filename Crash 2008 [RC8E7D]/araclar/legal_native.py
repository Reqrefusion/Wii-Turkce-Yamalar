"""Source-proven English legal screen notices, native Pure3D DXT1 tiles."""
import csv,hashlib,struct,io
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import G,chunks
TEXTURE='LEGAL_screen_English.tga'
@lru_cache(None)
def rows():
 with (G/'ceviri/legal.csv').open(encoding='utf-8-sig',newline='') as f:a=list(csv.DictReader(f))
 assert len(a)==2 and all(r['texture']==TEXTURE for r in a)
 assert [(int(r['x0']),int(r['y0']),int(r['x1']),int(r['y1'])) for r in a]==[(92,52,296,76),(16,76,384,96)]
 return a
def name(b,p,s):
 d=b[p+12:p+s];return d[1:1+d[0]].rstrip(b'\0').decode('ascii')
def patch(b,p,s,t):
 if name(b,p,s)!=TEXTURE:return None
 from native_assets import apply_tex
 return apply_tex(b[p:p+t],'legal',TEXTURE)

def patch_procedural(b,p,s,t):
 if name(b,p,s)!=TEXTURE:return None
 rr=rows();orig=b[p:p+t];assert all(hashlib.sha256(orig).hexdigest()==r['source_sha256'] for r in rr)
 # Only first two physical DDS tiles contain the actual visible text. Remaining
 # four palettized padding tiles, and all headers, remain byte-exact.
 ts=[]
 for ci,q,ss,tt in chunks(b,p+s,p+t):
  assert ci==0x19001
  (cj,k,vs,vt),=list(chunks(b,q+ss,q+tt));assert cj==0x19002 and vs==vt
  raw=b[k+16:k+vs];assert struct.unpack_from('<I',b,k+12)[0]==len(raw)
  ts.append((k+16-p,raw))
 assert len(ts)==6
 canvas=Image.new('RGBA',(384,128));x=0;images=[]
 for pos,raw in ts[:2]:
  assert raw[:4]==b'DDS ' and raw[84:88]==b'DXT1'
  im=Image.open(io.BytesIO(raw));im.load();im=ImageOps.flip(im)
  assert im.height==128 and im.width in (256,128)
  canvas.paste(im,(x,0));images.append((pos,raw,x,im.width));x+=im.width
 assert x==384
 draw=ImageDraw.Draw(canvas)
 for r in rr:
  l,y,R,B=map(int,[r['x0'],r['y0'],r['x1'],r['y1']]);draw.rectangle((l,y,R-1,B-1),fill=(0,0,0,255))
  font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',20 if y==52 else 19)
  left,top,right,bottom=font.getbbox(r['TR']);w,h=right-left,bottom-top
  assert 0<w<=R-l-4 and 0<h<=B-y-2
  xx=(l+R-w)//2-left;yy=(y+B-h)//2-top
  draw.text((xx,yy),r['TR'],font=font,fill=(255,255,255,255))
 out=bytearray(orig)
 for pos,raw,start,w in images:
  tile=ImageOps.flip(canvas.crop((start,0,start+w,128)));f=io.BytesIO();tile.save(f,format='DDS',pixel_format='DXT1');enc=f.getvalue();assert len(enc)==len(raw)
  for r in rr:
   l,y,R,B=map(int,[r['x0'],r['y0'],r['x1'],r['y1']]);l=max(0,l-start);R=min(w,R-start)
   if l>=R:continue
   assert l%4==R%4==y%4==B%4==0
   for j in range((128-B)//4,(128-y)//4):
    a=128+j*w//4*8+l//4*8;z=128+j*w//4*8+R//4*8;out[pos+a:pos+z]=enc[a:z]
 return bytes(out)
