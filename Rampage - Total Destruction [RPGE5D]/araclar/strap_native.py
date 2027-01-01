"""Source-guarded native CMPR safety bitmap. Other chunks and artwork are exact."""
import csv,hashlib,struct,io
from PIL import Image,ImageDraw,ImageFont
import pipeworks as p
SHA='8ae95553177ce4916839fc92a8d2fc77f6455775a3e5fc46437408a61b22b695'
DESC='fab46957d6a4dfa3c366c66e382148fd29ea9a9d5f150350999b357711d90465'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(root=p.ROOT):
 with (root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:rs=list(csv.DictReader(f))
 assert len(rs)==2
 for r in rs:
  assert r['member']=='4' and r['TR'] and r['EN']!=r['TR'] and r['TR'].count('\n')==r['EN'].count('\n')
  box=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));r['box']=box
 assert [r['box'] for r in rs]==[(48,40,592,104),(312,320,608,424)]
 return rs
def decode(raw,w=640,h=480):
 im=Image.new('RGBA',(w,h));px=im.load();pos=0
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for q in range(4):
    a,b,sel=struct.unpack_from('>HHI',raw,pos);pos+=8
    f=lambda v:((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31,255)
    u,v=f(a),f(b);pal=[u,v,tuple((2*x+y)//3 for x,y in zip(u,v)),tuple((x+2*y)//3 for x,y in zip(u,v))] if a>b else [u,v,tuple((x+y)//2 for x,y in zip(u,v)),(0,0,0,0)]
    for i in range(16):px[xx+q%2*4+i%4,yy+q//2*4+i//4]=pal[(sel>>(30-2*i))&3]
 assert pos==len(raw)
 return im
def encode(im):
 w,h=im.size;bio=io.BytesIO();im.convert('RGBA').save(bio,format='DDS',pixel_format='DXT1');d=bio.getvalue()
 assert d[84:88]==b'DXT1' and len(d)==128+w*h//2
 raw=d[128:];bw=w//4;out=bytearray()
 for y in range(0,h//4,2):
  for x in range(0,w//4,2):
   for dy,dx in ((0,0),(0,1),(1,0),(1,1)):
    o=((y+dy)*bw+x+dx)*8;a,b,ix=struct.unpack_from('<HHI',raw,o)
    rev=sum(((ix>>(2*j))&3)<<(30-2*j) for j in range(16));out+=struct.pack('>HHI',a,b,rev)
 return bytes(out)
def render(r):
 import os
 if os.environ.get('RPGE5D_SYSTEM_MODE')!='generated':
  from system_work import strap_mask
  return strap_mask(r)
 x,y,X,Y=r['box'];w,h=X-x,Y-y;top=r['style']=='cyan';name='arialbd.ttf' if top else 'arial.ttf'
 font=ImageFont.truetype('C:/Windows/Fonts/'+name,26 if top else 21)
 lines=r['TR'].split('\n');pitch=27 if top else 24
 while max(font.getlength(t) for t in lines)>w-12:
  font=ImageFont.truetype('C:/Windows/Fonts/'+name,font.size-1)
 im=Image.new('RGB',(w,h),'white');d=ImageDraw.Draw(im)
 for i,line in enumerate(lines):
  c=(0,174,219) if top else (126,126,126);xx=8 if top else 4;yy=4+i*pitch-fontextra(font,line)
  highlight='bağlantı kancasından'
  if not top and highlight in line:
   a,b=line.split(highlight,1);d.text((xx,yy),a,font=font,fill=c);xx+=font.getlength(a)
   d.text((xx,yy),highlight,font=font,fill=(219,45,56));xx+=font.getlength(highlight)
   d.text((xx,yy),b,font=font,fill=c)
  else:d.text((xx,yy),line,font=font,fill=c)
 return im
def fontextra(font,line):return font.getbbox(line)[1]
def patch(b,root=p.ROOT):
 a,t,rr=p.bdg(b);o,s,to,ts=rr[4];desc=b[a+o:a+o+s];raw=b[t+to:t+to+ts]
 assert sha(desc)==DESC and sha(raw)==SHA and len(raw)==153600
 old=decode(raw);new=bytearray(raw)
 for r in rows(root):
  x,y,X,Y=r['box'];im=render(r);enc=encode(im)
  for by in range(0,Y-y,8):
   for bx in range(0,X-x,8):
    # Preserve source macroblocks containing only untouched white background.
    a8=old.crop((x+bx,y+by,x+bx+8,y+by+8)).convert('RGB');b8=im.crop((bx,by,bx+8,by+8))
    if a8.getextrema()==((255,255),)*3 and b8.getextrema()==((255,255),)*3:continue
    pos=((y+by)//8*80+(x+bx)//8)*32;z=(by//8*((X-x)//8)+bx//8)*32
    new[pos:pos+32]=enc[z:z+32]
 assert bytes(new)!=raw
 return b[:t+to]+bytes(new)+b[t+to+ts:]
