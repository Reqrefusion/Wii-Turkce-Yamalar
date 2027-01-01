"""Native RCB 1024x512 CMPR text replacement. Source artwork bytes remain exact outside text blocks."""
import csv,struct,hashlib,io
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from avatar_codec import GAME
CSV=GAME/'ceviri/strap.csv'
def sha(b):return hashlib.sha256(b).hexdigest()
def header(d):
 assert len(d)==262224 and d[:4]==b'g4rc' and d[28:32]==b'g4rc'
 f=struct.unpack_from('>I',d,16)[0];w=(f&1023)+1;h=((f>>10)&1023)+1
 assert (w,h,f>>20)==(1024,512,14)
 return w,h
def decode(raw,w,h):
 im=Image.new('RGB',(w,h));px=im.load();p=0
 def rgb(v):return (v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for q in range(4):
    a,b,sel=struct.unpack_from('>HHI',raw,p);p+=8;u,v=rgb(a),rgb(b)
    pal=[u,v,tuple((2*x+y)//3 for x,y in zip(u,v)),tuple((x+2*y)//3 for x,y in zip(u,v))] if a>b else [u,v,tuple((x+y)//2 for x,y in zip(u,v)),(0,0,0)]
    for i in range(16):px[xx+(q%2)*4+i%4,yy+(q//2)*4+i//4]=pal[(sel>>(30-2*i))&3]
 assert p==len(raw)
 return im
def encode(im):
 w,h=im.size;assert w%8==h%8==0
 bio=io.BytesIO();im.convert('RGBA').save(bio,format='DDS',pixel_format='DXT1');dds=bio.getvalue();assert dds[84:88]==b'DXT1' and len(dds)==128+w*h//2
 raw=dds[128:];bw=w//4;out=bytearray()
 for y in range(0,h//4,2):
  for x in range(0,w//4,2):
   for dy,dx in ((0,0),(0,1),(1,0),(1,1)):
    o=((y+dy)*bw+x+dx)*8;a,b,ix=struct.unpack_from('<HHI',raw,o);rev=sum(((ix>>(2*j))&3)<<(30-2*j) for j in range(16));out+=struct.pack('>HHI',a,b,rev)
 return bytes(out)
def rows():
 with CSV.open(encoding='utf-8-sig',newline='') as f:rs=list(csv.DictReader(f))
 out={}
 for r in rs:
  assert r['TR'] and r['TR']!=r['EN'];r['box']=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));x,y,X,Y=r['box']
  assert x%8==y%8==X%8==Y%8==0 and 0<=x<X<=1024 and 0<=y<Y<=512
  assert r['TR'].count('\n')==r['EN'].count('\n')
  out.setdefault(r['member'],[]).append(r)
 assert len(rs)==8 and len(out)==4
 return out
def render(r):
 x,y,X,Y=r['box'];w,h=X-x,Y-y;bottom=r['style']=='blue';wide='_wide_' in r['member']
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bottom else 'C:/Windows/Fonts/arial.ttf', (25 if bottom else 25)*3)
 lines=r['TR'].split('\n');pitch=28 if bottom else 26;left=4 if bottom else 6;top=3 if bottom else 7
 scale=(.98 if wide else 1.27)
 lengths=[font.getbbox(t)[2]-font.getbbox(t)[0] for t in lines];scale=min(scale,(w-left-4)*3/max(lengths))
 im=Image.new('RGB',(w,h),'white')
 for i,line in enumerate(lines):
  a,b,c,d=font.getbbox(line);ink=Image.new('RGB',(c-a+6,d-b+6),'white');draw=ImageDraw.Draw(ink)
  draw.text((3-a,3-b),line,font=font,fill=(0,166,217) if bottom else (98,98,98))
  iw=max(1,round(ink.width*scale/3));ih=max(1,round(ink.height/3));assert left+iw<=w and top+i*pitch+ih<=h
  im.paste(ink.resize((iw,ih),Image.Resampling.LANCZOS),(left,top+i*pitch))
 return im
def patch(d,rs):
 w,h=header(d);raw=d[80:];out=bytearray(raw);old=decode(raw,w,h)
 for r in rs:
  assert sha(d)==r['source_sha']
  from native_system import strap_image
  x,y,X,Y=r['box'];img=strap_image(d,r);coded=encode(img);stride=(X-x)//8*32
  for by in range(0,Y-y,8):
   for bx in range(0,X-x,8):
    o=((y+by)//8*(w//8)+(x+bx)//8)*32;v=(by//8)*stride+bx//8*32
    a=old.crop((x+bx,y+by,x+bx+8,y+by+8));b=img.crop((bx,by,bx+8,by+8))
    if a.getextrema()==((255,255),)*3 and b.getextrema()==((255,255),)*3:continue
    out[o:o+32]=coded[v:v+32]
 return d[:80]+bytes(out)
