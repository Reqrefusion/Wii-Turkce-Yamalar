"""Translate only source-proven English text cells in Nintendo RGB5A3/IA4 TLS."""
from pathlib import Path
import struct,hashlib,csv
from collections import defaultdict
import native_editable as E
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P/tls_1230/DATA/files'
FACE='C:/Windows/Fonts/arialbi.ttf'
COUNTS={'csd/textures/commonPauseus.tls':8,'csd/textures/commonTimingus.tls':5,'csd/textures/nowloadingus.tls':1,'csd/textures/commonGradeus.tls':5}
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(root=ROOT):
 result=defaultdict(list)
 for r in csv.DictReader((root/'ceviri/tls_ui.csv').open(encoding='utf-8-sig',newline='')):
  result[r['path']].append(r)
 assert {k:len(v) for k,v in result.items()}==COUNTS
 return result
def info(raw,i):
 m,n,t=struct.unpack_from('>III',raw);assert m==0x0020af30 and i<n
 th,pal=struct.unpack_from('>II',raw,t+8*i);h,w,f,off=struct.unpack_from('>HHII',raw,th)
 assert f in (2,5) and not pal and w%8==0 and h%4==0
 return w,h,f,off
def native_offset(x,y,w,f,off):
 tw=4 if f==5 else 8
 stride=2 if f==5 else 1
 return off+((y//4)*(w//tw)+x//tw)*32+(y%4*tw+x%tw)*stride
def decode(v,f):
 if f==2:return ((v&15)*17,)*3+((v>>4)*17,)
 if v&0x8000:return tuple(((v>>s)&31)*255//31 for s in (10,5,0))+(255,)
 return tuple(((v>>s)&15)*17 for s in (8,4,0))+((v>>12&7)*255//7,)
def encode(p,f):
 r,g,b,a=p
 if f==2:return bytes([(round(a*15/255)<<4)|round(r*15/255)])
 if a>=250:v=0x8000|round(r*31/255)<<10|round(g*31/255)<<5|round(b*31/255)
 else:v=round(a*7/255)<<12|round(r*15/255)<<8|round(g*15/255)<<4|round(b*15/255)
 return v.to_bytes(2,'big')
def texture(raw,i):
 w,h,f,o=info(raw,i);im=Image.new('RGBA',(w,h));pix=im.load();n=2 if f==5 else 1
 for y in range(h):
  for x in range(w):
   p=native_offset(x,y,w,f,o);pix[x,y]=decode(int.from_bytes(raw[p:p+n],'big'),f)
 return im
def label(text,w,h,f):
 font=ImageFont.truetype(FACE,120)
 stroke=12 if f==5 else 0
 l,t,r,b=font.getbbox(text,stroke_width=stroke)
 q=Image.new('RGBA',(r-l+40,b-t+40))
 ImageDraw.Draw(q).text((20-l,20-t),text,font=font,fill=(255,255,255,255),stroke_width=stroke,stroke_fill=(8,41,98,255))
 q=q.crop(q.getchannel('A').getbbox())
 scale=min(w/q.width,h/q.height)
 size=(max(1,min(w,round(q.width*scale))),max(1,min(h,round(q.height*scale))))
 return q.resize(size,Image.Resampling.LANCZOS)

GRADE={'GOOD!':((255,230,65),),'NICE!':((255,123,172),),'GREAT!':((255,41,32),),'PERFECT!':((139,255,57),(230,255,57),(57,222,255),(123,65,255),(255,57,172),(255,65,90),(255,156,65)),'MISSED':((131,131,131),)}
def grade_label(r,w,h):
 font=ImageFont.truetype('C:/Windows/Fonts/impact.ttf',120)
 text=r['TR'];l,t,R,B=font.getbbox(text,stroke_width=18)
 q=Image.new('RGBA',(R-l+40,B-t+40));d=ImageDraw.Draw(q);xy=(20-l,20-t)
 d.text(xy,text,font=font,fill='white',stroke_width=18,stroke_fill=(16,41,49,255))
 d.text(xy,text,font=font,fill='white',stroke_width=7,stroke_fill='white')
 colors=GRADE[r['EN']]
 for i,ch in enumerate(text):
  x=xy[0]+font.getlength(text[:i]);color=colors[i%len(colors)]
  d.text((x,xy[1]),ch,font=font,fill=color+(255,))
 q=q.crop(q.getchannel('A').getbbox());factor=min(w/q.width,h/q.height)
 return q.resize((max(1,min(w,round(q.width*factor))),max(1,min(h,round(q.height*factor)))),Image.Resampling.LANCZOS)

def patch(path,raw,rs):
 out=bytearray(raw);done=set();changed=0
 for r in rs:
  assert r['path']==path and sha(raw)==r['source_sha256'] and r['EN']!=r['TR']
  i,y0,y1=map(int,(r['texture'],r['y0'],r['y1']))
  assert not any((i,y) in done for y in range(y0,y1));done.update((i,y) for y in range(y0,y1))
  w,h,f,o=info(raw,i);assert 0<=y0<y1<=h
  org=texture(raw,i).crop((0,y0,w,y1));bbox=org.getchannel('A').getbbox();assert bbox
  x0,a,x1,b=bbox
  def make():
   p=grade_label(r,x1-x0,b-a) if path.endswith('/commonGradeus.tls') else label(r['TR'],x1-x0,b-a,f)
   assert p.getchannel('A').getbbox()==(0,0,p.width,p.height)
   canvas=Image.new('RGBA',(w,y1-y0))
   xx=x1-p.width if f==2 else (x0+x1-p.width)//2;yy=(a+b-p.height)//2
   canvas.paste(p,(xx,yy));return canvas.crop((x0,a,x1,b))
  canvas=E.get(raw,r,(x0,y0+a,x1,y0+b),make)
  for y in range(a,b):
   for x in range(x0,x1):
    old=org.getpixel((x,y));new=canvas.getpixel((x-x0,y-a))
    if not old[3] and not new[3]:continue
    pos=native_offset(x,y+y0,w,f,o);v=encode(new,f)
    if out[pos:pos+len(v)]!=v:changed+=1
    out[pos:pos+len(v)]=v
 assert changed>0
 return bytes(out),changed
def patches(root=ROOT,source=SOURCE):
 for path,rs in rows(root).items():
  raw=(source/path).read_bytes();new,n=patch(path,raw,rs)
  yield path,raw,new,len(rs),n
