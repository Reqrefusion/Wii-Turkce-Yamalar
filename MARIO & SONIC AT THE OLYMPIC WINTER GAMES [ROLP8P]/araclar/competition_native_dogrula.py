"""Independent RGB5A3 source locale, raster and unchanged-byte oracle."""
import math,csv,collections,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from pause_native_dogrula import native,alpha,box,SOURCE,ALT
COUNTS={'csd/textures/SportsSelectus.tls':4,'csd/textures/OlympicMenuRecordus.tls':6,'csd/textures/TeamSelectus.tls':2,'csd/textures/resultNormalus.tls':8,'csd/textures/WifiMenuRankingus.tls':5, 'csd/textures/WifiMenuus.tls':3, 'csd/textures/playSelectus.tls':5, 'csd/textures/BestRecordus.tls':2}
GEOM={'csd/textures/SportsSelectus.tls':[(2,0,40),(2,40,80),(10,0,64),(10,64,128)],'csd/textures/OlympicMenuRecordus.tls':[(1,y,y+40) for y in range(0,240,40)],'csd/textures/TeamSelectus.tls':[(1,0,24),(1,24,48)],'csd/textures/resultNormalus.tls':[(20,y,y+24) for y in range(0,192,24)],'csd/textures/WifiMenuRankingus.tls':[(1, 0, 64), (1, 64, 128), (1, 128, 192), (3, 0, 64), (5, 0, 24)], 'csd/textures/WifiMenuus.tls':[(1, 0, 64), (1, 64, 128), (3, 0, 64)], 'csd/textures/playSelectus.tls':[(1, 0, 40), (1, 40, 80), (1, 80, 120), (2, 0, 40), (2, 40, 80)], 'csd/textures/BestRecordus.tls':[(36, 0, 24), (36, 24, 48)]}
def tup(s):return tuple(map(int,s.split(',')))
def rows(root):
 out=collections.defaultdict(list)
 with (root/'ceviri/competition_native.csv').open(encoding='utf8',newline='') as f:
  for r in csv.DictReader(f):out[r['path']].append(r)
 assert {p:len(rs) for p,rs in out.items()}==COUNTS
 for p,rs in out.items():assert [tuple(map(int,(r['texture'],r['y0'],r['y1']))) for r in rs]==GEOM[p]
 return out
def verify(path,src,new,rs):
 assert len(src)==len(new) and len(rs)==COUNTS[path];allowed=set();count=0
 for r in rs:
  assert hashlib.sha256(src).hexdigest()==r['source_sha'] and r['TR']!=r['EN']
  i,y0,y1=map(int,(r['texture'],r['y0'],r['y1']));w,h,m=native(src,i);assert native(new,i)==(w,h,m);B=box(src,m,y0,y1);assert B==tup(r['box']);boxes=[B]
  for l in ('fr','ge','it'):
   z=(ALT/(Path(path).name[:-6]+l+'.tls')).read_bytes();assert hashlib.sha256(z).hexdigest()==r[l+'_sha'];W,H,k=native(z,i);assert (W,H)==(w,h);b=box(z,k,y0,y1);assert b==tup(r[l+'_box']);boxes.append(b)
  x0=min(b[0] for b in boxes);a=min(b[1] for b in boxes);x1=max(b[2] for b in boxes);b=max(b[3] for b in boxes);assert (x0,a,x1,b)==tup(r['roi'])
  W,H=x1-x0,b-a;source_box=boxes[0];limit=H if '\n' in r['TR'] else source_box[3]-source_box[1];style=r['style'];font=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if style.startswith('upright') else 'arialnbi.ttf' if 'narrow' in style else 'arialbi.ttf'),120);sw=int(r['stroke']);L,T,R,D=ImageDraw.Draw(Image.new('L',(1,1))).multiline_textbbox((0,0),r['TR'],font=font,spacing=2,stroke_width=sw,align='center' if 'center-lines' in style else 'left')
  L,T,R,D=math.floor(L),math.floor(T),math.ceil(R),math.ceil(D);z=Image.new('RGBA',(R-L+80,D-T+80));ImageDraw.Draw(z).multiline_text((40-L,40-T),r['TR'],font=font,fill='white',stroke_width=sw,stroke_fill=tup(r['border'])+(255,),spacing=2,align='center' if 'center-lines' in style else 'left');z=z.crop(z.getbbox());s=min(W/z.width,limit/z.height);z=z.resize((min(W,round(z.width*s)),min(limit,round(z.height*s))),Image.Resampling.LANCZOS)
  left=0 if style.startswith('left') else W-z.width if style.startswith('right') else (W-z.width)//2;top=H-z.height if 'bottom' in style else max(0,min(H-z.height,(source_box[1]+source_box[3]-2*a-z.height)//2));n=0
  for Y in range(a,b):
   for X in range(x0,x1):
    pos=m[X,y0+Y];assert pos not in allowed;allowed.update((pos,pos+1));x,y=X-x0-left,Y-a-top
    R,G,B,A=z.getpixel((x,y)) if 0<=x<z.width and 0<=y<z.height else (0,0,0,0)
    v=32768|round(R*31/255)*1024|round(G*31/255)*32|round(B*31/255) if A>=250 else round(A*7/255)*4096|round(R*15/255)*256|round(G*15/255)*16|round(B*15/255)
    qa=255 if v>=32768 else ((v//4096)%8)*255//7;expected=src[pos:pos+2] if not qa and not alpha(src,pos) else v.to_bytes(2,'big');assert new[pos:pos+2]==expected;n+=expected!=src[pos:pos+2]
  B=box(new,m,y0,y1);assert n and x0<=B[0]<B[2]<=x1 and a<=B[1]<B[3]<=b;count+=n
 assert all(x==y or j in allowed for j,(x,y) in enumerate(zip(src,new)))
 return len(rs),count
