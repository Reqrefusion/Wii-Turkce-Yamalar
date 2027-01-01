"""Source-proven English legal screen notices, native Pure3D DXT1 tiles."""
import csv,hashlib,struct,io
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import G,chunks
TEXTURES={'LEGAL_screen_English.tga': '74be4ec047054948fbe941bf40a2e303713929fed223314ba8bbec81c708f7b9', 'LEGAL_screen_English_UK.tga': '930141515e57e8ac747f680f89af4a78090698e30ea1c7ac2ea79d141c881165'}
@lru_cache(None)
def rows():
 with (G/'ceviri/legal.csv').open(encoding='utf-8-sig',newline='') as f:a=list(csv.DictReader(f))
 assert len(a)==4 and set(r['texture'] for r in a)==TEXTURES.keys()
 out={k:[r for r in a if r['texture']==k] for k in TEXTURES}
 for k,v in out.items():
  assert len(v)==2 and [(int(r['x0']),int(r['y0']),int(r['x1']),int(r['y1'])) for r in v]==[(136,140,312,156),(72,160,384,180)]
 return out
def name(b,p,s):
 d=b[p+12:p+s];return d[1:1+d[0]].rstrip(b'\0').decode('ascii')
def patch(b,p,s,t):
 nm=name(b,p,s)
 if nm not in TEXTURES:return None
 rr=rows()[nm];orig=b[p:p+t];assert hashlib.sha256(orig).hexdigest()==TEXTURES[nm] and all(TEXTURES[nm]==r['source_sha256'] for r in rr)
 # Only first three physical DDS tiles contain the actual visible text. Remaining
 # five palettized PNG tiles, and all headers, remain byte-exact.
 ts=[]
 for ci,q,ss,tt in chunks(b,p+s,p+t):
  assert ci==0x19001
  (cj,k,vs,vt),=list(chunks(b,q+ss,q+tt));assert cj==0x19002 and vs==vt
  raw=b[k+16:k+vs];assert struct.unpack_from('<I',b,k+12)[0]==len(raw)
  ts.append((k+16-p,raw))
 assert len(ts)==8
 canvas=Image.new('RGBA',(448,256));x=0;images=[]
 for pos,raw in ts[:3]:
  assert raw[:4]==b'DDS ' and raw[84:88]==b'DXT1'
  im=Image.open(io.BytesIO(raw));im.load();im=ImageOps.flip(im)
  assert im.height==256 and im.width in (256,128,64)
  canvas.paste(im,(x,0));images.append((pos,raw,x,im.width));x+=im.width
 assert x==448
 from native_work import legal_apply
 canvas=legal_apply(orig,canvas,rr)
 out=bytearray(orig)
 for pos,raw,start,w in images:
  tile=ImageOps.flip(canvas.crop((start,0,start+w,256)));f=io.BytesIO();tile.save(f,format='DDS',pixel_format='DXT1');enc=f.getvalue();assert len(enc)==len(raw)
  for r in rr:
   l,y,R,B=map(int,[r['x0'],r['y0'],r['x1'],r['y1']]);l=max(0,l-start);R=min(w,R-start)
   if l>=R:continue
   assert l%4==R%4==y%4==B%4==0
   for j in range((256-B)//4,(256-y)//4):
    a=128+j*w//4*8+l//4*8;z=128+j*w//4*8+R//4*8;out[pos+a:pos+z]=enc[a:z]
 return bytes(out)
