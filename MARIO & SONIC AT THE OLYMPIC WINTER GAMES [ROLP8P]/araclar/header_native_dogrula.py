"""Independent native-coordinate, source gradient, raster and unchanged art check."""
import csv,hashlib,collections
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from pause_native_dogrula import native,alpha,box,SOURCE,ALT
PATH='csd/textures/menuTitleHeaderus.tls'
def rows(root):
 with (root/'ceviri/header_native.csv').open(encoding='utf8',newline='') as f:rr=list(csv.DictReader(f))
 assert [(int(r['texture']),int(r['y0'])) for r in rr]==[(i,j*24) for i,n in ((5,7),(8,8)) for j in range(n)] and all(r['path']==PATH for r in rr)
 return {PATH:rr}
def rgb(raw,j):
 v=int.from_bytes(raw[j:j+2],'big')
 return tuple((v//(2**s)%32)*255//31 for s in (10,5,0)) if v>=32768 else tuple((v//(2**s)%16)*17 for s in (8,4,0))
def verify(path,src,new,rr):
 assert path==PATH and len(src)==len(new)==243040 and len(rr)==15;allowed=set();count=0
 for r in rr:
  assert hashlib.sha256(src).hexdigest()==r['source_sha'] and r['EN']!=r['TR'];i,y0,y1=map(int,(r['texture'],r['y0'],r['y1']));w,h,m=native(src,i);assert native(new,i)==(w,h,m) and (w,h)==((80,216) if i==5 else (224,192));x0,a,x1,b=box(src,m,y0,y1);assert (x0,a,x1,b)==tuple(map(int,r['box'].split(',')))
  for l in ('fr','ge','it'):
   z=(ALT/f'menuTitleHeader{l}.tls').read_bytes();assert hashlib.sha256(z).hexdigest()==r[l+'_sha'];W,H,k=native(z,i);assert (W,H)==(w,h) and box(z,k,y0,y1)==tuple(map(int,r[l+'_box'].split(',')))
  W,H=x1-x0,b-a;border=tuple(map(int,r['border'].split(',')));assert border==((0,57,82) if i==5 else (8,41,98));font=ImageFont.truetype('C:/Windows/Fonts/arialnbi.ttf' if i==5 else 'C:/Windows/Fonts/arialbi.ttf',120);txt=r['TR'];L,T,R,B=font.getbbox(txt,stroke_width=9);masks=[]
  for sw in (9,0):
   im=Image.new('L',(R-L+80,B-T+80));ImageDraw.Draw(im).text((40-L,40-T),txt,font=font,fill=255,stroke_width=sw,stroke_fill=255);masks.append(im)
  roi=masks[0].getbbox();masks=[im.crop(roi) for im in masks];s=min(W/masks[0].width,H/masks[0].height);size=(min(W,round(masks[0].width*s)),min(H,round(masks[0].height*s)));O,I=[im.resize(size,Image.Resampling.LANCZOS) for im in masks];left=(W-size[0])//2 if i==5 else 0;top=(H-size[1])//2
  colors={}
  for Y in range(H):
   hst=collections.Counter()
   for X in range(W):
    pos=m[x0+X,y0+a+Y];c=rgb(src,pos)
    if alpha(src,pos)==255 and (c[0]>=230 and c[1]>=130 and c[2]<=140 if i==5 else min(c)>=145):hst[c]+=1
   if hst:colors[Y]=hst.most_common(1)[0][0]
  n=0
  for Y in range(H):
   for X in range(W):
    pos=m[x0+X,y0+a+Y];assert pos not in allowed;allowed.update((pos,pos+1));xx,yy=X-left,Y-top
    if 0<=xx<size[0] and 0<=yy<size[1]:A=O.getpixel((xx,yy));v=min(A,I.getpixel((xx,yy)))
    else:A=v=0
    if A:
     c=colors[min(colors,key=lambda j:abs(j-Y))];red,green,blue=(round((border[k]*(A-v)+c[k]*v)/A) for k in range(3))
    else:red=green=blue=0
    val=32768|round(red*31/255)*1024|round(green*31/255)*32|round(blue*31/255) if A>=250 else round(A*7/255)*4096|round(red*15/255)*256|round(green*15/255)*16|round(blue*15/255)
    qa=255 if val>=32768 else ((val//4096)%8)*255//7;expected=src[pos:pos+2] if not qa and not alpha(src,pos) else val.to_bytes(2,'big');assert expected==new[pos:pos+2];n+=expected!=src[pos:pos+2]
  q=box(new,m,y0,y1);assert n and x0<=q[0]<q[2]<=x1 and a<=q[1]<q[3]<=b;count+=n
 assert all(a==b or j in allowed for j,(a,b) in enumerate(zip(src,new)))
 return len(rr),count
