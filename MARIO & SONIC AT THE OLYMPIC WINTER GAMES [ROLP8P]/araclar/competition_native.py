"""Native sports, records, team and score UI text; only proven locale cell extents."""
import math,csv,collections
from pathlib import Path
import native_editable as E
from PIL import Image,ImageDraw,ImageFont
import pause_native as q,tls_ui as t
ROOT=q.ROOT;SOURCE=q.SOURCE;ALT=q.ALT
COUNTS={'csd/textures/SportsSelectus.tls':4,'csd/textures/OlympicMenuRecordus.tls':6,'csd/textures/TeamSelectus.tls':2,'csd/textures/resultNormalus.tls':8,'csd/textures/WifiMenuRankingus.tls':5, 'csd/textures/WifiMenuus.tls':3, 'csd/textures/playSelectus.tls':5, 'csd/textures/BestRecordus.tls':2}
def rows(root=ROOT):
 out=collections.defaultdict(list)
 with (root/'ceviri/competition_native.csv').open(encoding='utf8',newline='') as f:
  for r in csv.DictReader(f):out[r['path']].append(r)
 assert {p:len(rs) for p,rs in out.items()}==COUNTS
 return out
def label(r,w,h):
 style=r['style'];face='arialbd.ttf' if style.startswith('upright') else 'arialnbi.ttf' if 'narrow' in style else 'arialbi.ttf'
 font=ImageFont.truetype('C:/Windows/Fonts/'+face,120);txt=r['TR'];sw=int(r['stroke'])
 L,T,R,B=ImageDraw.Draw(Image.new('L',(1,1))).multiline_textbbox((0,0),txt,font=font,spacing=2,stroke_width=sw,align='center' if 'center-lines' in style else 'left')
 L,T,R,B=math.floor(L),math.floor(T),math.ceil(R),math.ceil(B);z=Image.new('RGBA',(R-L+24,B-T+24));ImageDraw.Draw(z).multiline_text((12-L,12-T),txt,font=font,fill='white',stroke_width=sw,stroke_fill=q.tup(r['border'])+(255,),spacing=2,align='center' if 'center-lines' in style else 'left');z=z.crop(z.getbbox())
 s=min(w/z.width,h/z.height);return z.resize((min(w,round(z.width*s)),min(h,round(z.height*s))),Image.Resampling.LANCZOS)
def patch(path,raw,rs):
 out=bytearray(raw);total=0;seen=set()
 for r in rs:
  assert q.sha(raw)==r['source_sha'] and r['path']==path
  i,y0,y1=map(int,(r['texture'],r['y0'],r['y1']));w,h,f,o=t.info(raw,i);assert f==5 and 0<=y0<y1<=h
  assert not any((i,y) in seen for y in range(y0,y1));seen.update((i,y) for y in range(y0,y1))
  im=t.texture(raw,i).crop((0,y0,w,y1));src=im.getbbox();assert src==q.tup(r['box']);boxes=[src]
  for l in ('fr','ge','it'):
   z=(ALT/(Path(path).name[:-6]+l+'.tls')).read_bytes();assert q.sha(z)==r[l+'_sha'];a=t.texture(z,i);assert a.size==(w,h);b=a.crop((0,y0,w,y1)).getbbox();assert b==q.tup(r[l+'_box']);boxes.append(b)
  x0,a,x1,b=tuple((min if k<2 else max)(bb[k] for bb in boxes) for k in range(4));assert (x0,a,x1,b)==q.tup(r['roi'])
  def make():
   W,H=x1-x0,b-a;z=label(r,W,H if '\n' in r['TR'] else src[3]-src[1]);style=r['style']
   left=0 if style.startswith('left') else W-z.width if style.startswith('right') else (W-z.width)//2
   top=H-z.height if 'bottom' in style else max(0,min(H-z.height,(src[1]+src[3]-2*a-z.height)//2))
   canvas=Image.new('RGBA',(W,H));canvas.paste(z,(left,top));return canvas
  canvas=E.get(raw,r,(x0,y0+a,x1,y0+b),make);n=0
  for Y in range(a,b):
   for X in range(x0,x1):
    c=canvas.getpixel((X-x0,Y-a));v=t.encode(c,5)
    if not im.getpixel((X,Y))[3] and not t.decode(int.from_bytes(v,'big'),5)[3]:continue
    pos=t.native_offset(X,Y+y0,w,5,o);n+=v!=out[pos:pos+2];out[pos:pos+2]=v
  assert n;total+=n
 return bytes(out),total
def patches(root=ROOT,source=SOURCE):
 for path,rr in rows(root).items():
  old=(source/path).read_bytes();new,n=patch(path,old,rr);yield path,old,new,len(rr),n
