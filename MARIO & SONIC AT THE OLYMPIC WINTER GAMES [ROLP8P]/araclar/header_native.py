"""Native isolated menu header RGB5A3 labels with source row-color gradients."""
import csv,collections
from pathlib import Path
import native_editable as E
from PIL import Image,ImageDraw,ImageFont
import pause_native as q,tls_ui as t
ROOT=q.ROOT;SOURCE=q.SOURCE;ALT=q.ALT;PATH='csd/textures/menuTitleHeaderus.tls'
def rows(root=ROOT):
 with (root/'ceviri/header_native.csv').open(encoding='utf8',newline='') as f:rr=list(csv.DictReader(f))
 assert [(int(r['texture']),int(r['y0'])) for r in rr]==[(i,j*24) for i,n in ((5,7),(8,8)) for j in range(n)] and all(r['path']==PATH for r in rr)
 return rr
def raster(r,org):
 i=int(r['texture']);x0,a,x1,b=q.tup(r['box']);w,h=x1-x0,b-a;border=q.tup(r['border']);font=ImageFont.truetype('C:/Windows/Fonts/arialnbi.ttf' if i==5 else 'C:/Windows/Fonts/arialbi.ttf',120);txt=r['TR'];sw=9;L,T,R,B=font.getbbox(txt,stroke_width=sw);masks=[]
 for stroke in (sw,0):
  z=Image.new('L',(R-L+30,B-T+30));ImageDraw.Draw(z).text((15-L,15-T),txt,font=font,fill=255,stroke_width=stroke,stroke_fill=255);masks.append(z)
 roi=masks[0].getbbox();masks=[z.crop(roi) for z in masks];s=min(w/masks[0].width,h/masks[0].height);size=(min(w,round(masks[0].width*s)),min(h,round(masks[0].height*s)));outer,inner=[z.resize(size,Image.Resampling.LANCZOS) for z in masks];left=(w-size[0])//2 if i==5 else 0;top=(h-size[1])//2;canvas=Image.new('RGBA',(w,h));colors={}
 for y in range(h):
  hist=collections.Counter(c[:3] for x in range(x0,x1) for c in [org.getpixel((x,a+y))] if c[3]==255 and (c[0]>=230 and c[1]>=130 and c[2]<=140 if i==5 else min(c[:3])>=145));
  if hist:colors[y]=hist.most_common(1)[0][0]
 assert colors
 for y in range(size[1]):
  yy=y+top;c=colors[min(colors,key=lambda j:abs(j-yy))]
  for x in range(size[0]):
   alpha=outer.getpixel((x,y));v=min(alpha,inner.getpixel((x,y)))
   if alpha:canvas.putpixel((x+left,yy),tuple(round((border[k]*(alpha-v)+c[k]*v)/alpha) for k in range(3))+(alpha,))
 return canvas
def patch(raw,rr):
 out=bytearray(raw);total=0
 for r in rr:
  assert q.sha(raw)==r['source_sha'];i,y0,y1=map(int,(r['texture'],r['y0'],r['y1']));w,h,f,o=t.info(raw,i);assert f==5 and y1==y0+24;org=t.texture(raw,i).crop((0,y0,w,y1));x0,a,x1,b=org.getbbox();assert (x0,a,x1,b)==q.tup(r['box'])
  for l in ('fr','ge','it'):
   z=(ALT/f'menuTitleHeader{l}.tls').read_bytes();assert q.sha(z)==r[l+'_sha'];im=t.texture(z,i);assert im.size==(w,h) and im.crop((0,y0,w,y1)).getbbox()==q.tup(r[l+'_box'])
  im=E.get(raw,r,(x0,y0+a,x1,y0+b),lambda:raster(r,org));n=0
  for y in range(a,b):
   for x in range(x0,x1):
    c=im.getpixel((x-x0,y-a));v=t.encode(c,5)
    if not org.getpixel((x,y))[3] and not t.decode(int.from_bytes(v,'big'),5)[3]:continue
    j=t.native_offset(x,y+y0,w,5,o);n+=v!=out[j:j+2];out[j:j+2]=v
  assert n;total+=n
 return bytes(out),total
def patches(root=ROOT,source=SOURCE):
 raw=(source/PATH).read_bytes();rr=rows(root);new,n=patch(raw,rr);yield PATH,raw,new,len(rr),n
