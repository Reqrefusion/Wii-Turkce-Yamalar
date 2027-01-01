"""CI8 standalone ceremony sentence. Only original label pixels may change."""
import csv,hashlib,struct
from pathlib import Path
from functools import lru_cache
import native_editable as E
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
WORK=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P'
SOURCE=WORK/'tls_1230/DATA/files'
ALT=WORK/'grade_locale/DATA/files/csd/textures'
PATH='csd/textures/GradeCeremonyus.tls'
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(root=ROOT):
 with (root/'ceviri/grade_ci8.csv').open(encoding='utf-8-sig',newline='') as f:r=list(csv.DictReader(f))
 assert len(r)==1 and r[0]['path']==PATH and r[0]['texture']=='8'
 return r
def rgb5a3(v):
 if v&0x8000:return tuple(((v>>s)&31)*255//31 for s in (10,5,0))+(255,)
 return tuple(((v>>s)&15)*17 for s in (8,4,0))+((v>>12&7)*255//7,)
def info(b,i):
 magic,n,t=struct.unpack_from('>III',b);assert magic==0x0020af30 and i<n
 th,ph=struct.unpack_from('>II',b,t+i*8);h,w,fmt,o=struct.unpack_from('>HHII',b,th)
 q,_,_,pf,po=struct.unpack_from('>HBBII',b,ph);assert fmt==9 and q==256 and pf==2
 pal=tuple(rgb5a3(v) for v in struct.unpack_from('>256H',b,po))
 assert o+((w+7)//8)*((h+3)//4)*32<=len(b)
 return w,h,o,pal
def at(w,o,x,y):return o+((y//4)*((w+7)//8)+x//8)*32+(y%4)*8+x%8
def texture(b,i=8):
 w,h,o,pal=info(b,i);im=Image.new('RGBA',(w,h));pix=im.load()
 for y in range(h):
  for x in range(w):pix[x,y]=pal[b[at(w,o,x,y)]]
 return im
def paint(text,w,h):
 font=ImageFont.truetype('C:/Windows/Fonts/arialbi.ttf',120)
 l,t,r,b=font.getbbox(text,stroke_width=12)
 canvas=Image.new('RGBA',(r-l+40,b-t+40));ImageDraw.Draw(canvas).text((20-l,20-t),text,font=font,fill='white',stroke_width=12,stroke_fill=(8,41,98,255))
 canvas=canvas.crop(canvas.getchannel('A').getbbox());s=min(w/canvas.width,h/canvas.height)
 canvas=canvas.resize((min(w,max(1,round(canvas.width*s))),min(h,max(1,round(canvas.height*s)))),Image.Resampling.LANCZOS)
 out=Image.new('RGBA',(w,h));out.paste(canvas,((w-canvas.width)//2,(h-canvas.height)//2));return out
def prove(row):
 for lang in ('fr','ge','it'):
  b=(ALT/f'GradeCeremony{lang}.tls').read_bytes();assert sha(b)==row[lang+'_sha']
  im=texture(b);assert im.size==(542,40) and im.getbbox()==tuple(map(int,row[lang+'_box'].split(',')))
def patch(raw,row):
 assert sha(raw)==row['source_sha'] and row['EN']!=row['TR'];prove(row)
 w,h,o,pal=info(raw,8);assert (w,h)==(542,40)
 im=texture(raw);box=tuple(map(int,row['box'].split(',')));assert im.getbbox()==box
 x0,y0,x1,y1=box;ink=E.get(raw,row,box,lambda:paint(row['TR'],x1-x0,y1-y0))
 @lru_cache(None)
 def nearest(p):
  if not p[3]:return 72
  def metric(i):
   c=pal[i];return sum((c[j]*c[3]-p[j]*p[3])**2 for j in range(3))+(255*(c[3]-p[3]))**2
  return min(range(256),key=metric)
 out=bytearray(raw);changed=0;assert pal[72][3]==0
 for y in range(y0,y1):
  for x in range(x0,x1):
   pos=at(w,o,x,y);p=ink.getpixel((x-x0,y-y0));old=pal[raw[pos]]
   if not p[3] and not old[3]:continue
   idx=nearest(p);changed+=idx!=raw[pos];out[pos]=idx
 assert changed and texture(out).getbbox()
 return bytes(out),changed
def patches(root=ROOT,source=SOURCE):
 for r in rows(root):
  raw=(source/PATH).read_bytes();new,n=patch(raw,r);yield PATH,raw,new,1,n
