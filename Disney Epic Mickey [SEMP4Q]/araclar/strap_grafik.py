"""Gamebryo Wii native tiled RGBA8 safety art; preserve all non-text pixels."""
from controls_grafik import ROOT,SOURCE,sha,box
import csv,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
def specs():return list(csv.DictReader((ROOT/'ceviri/strap_grafik.csv').open(encoding='utf8',newline='')))
def decode(b):
 assert len(b)==1229078 and b.startswith(b'Gamebryo File Format, Version 20.6.5.0\n')
 assert b[0xf2:0xfa]==bytes.fromhex('00000280000001e0') and b[-8:]==bytes.fromhex('0000000100000000')
 a=np.frombuffer(b[270:-8],dtype='uint8').reshape(120,160,2,4,4,2).transpose(0,3,1,4,2,5).reshape(480,640,4).copy()
 assert np.all(a[:,:,0]==255)
 return a
def encode(b,a):
 return b[:270]+a.reshape(120,4,160,4,2,2).transpose(0,2,4,1,3,5).tobytes()+b[-8:]
def render(b,rows):
 assert len(rows)==2 and all(sha(b)==x['sha256'] for x in rows)
 a=decode(b)
 for r in rows:
  x,y,X,Y=box(r);area=a[y:Y,x:X];w,h=X-x,Y-y
  gray=r['style']=='gray';rgb=area[:,:,1:4]
  if gray:assert np.all(rgb[:,:,0]==rgb[:,:,1]) and np.all(rgb[:,:,1]==rgb[:,:,2])
  else:assert np.all(rgb[:,:,0].astype(int)-rgb[:,:,1]<=2) and np.all(rgb[:,:,1].astype(int)-rgb[:,:,2]<=2)
  from native_inputs import generated,strap_image
  if not generated():img=strap_image(b,r)
  else:
   fpath=Path.home().drive+'/Windows/Fonts/'+('arial.ttf' if gray else 'arialbd.ttf')
   lines=r['TR'].split('\n');assert len(lines)==r['EN'].count('\n')+1
   for size in range(23 if gray else 24,13,-1):
    font=ImageFont.truetype(fpath,size);bb=[font.getbbox(line) for line in lines]
    lineheight=size+2;maxw=max(q[2]-q[0] for q in bb)
    if maxw<=w-4 and lineheight*(len(lines)-1)+max(q[3]-q[1] for q in bb)<=h-3:break
   else:raise ValueError('native safety text overflow')
   img=Image.new('RGB',(w,h),'white');d=ImageDraw.Draw(img)
   color=(97,97,97) if gray else (0,168,218)
   for i,(line,q) in enumerate(zip(lines,bb)):d.text((2-q[0],2+i*lineheight-q[1]),line,fill=color,font=font)
  area[:,:,1:4]=np.asarray(img)
 return encode(b,a)
def build_strap():
 rr=specs();paths=sorted({r['path'] for r in rr});assert len(paths)==4
 return {p:render((SOURCE/p).read_bytes(),[r for r in rr if r['path']==p]) for p in paths}
