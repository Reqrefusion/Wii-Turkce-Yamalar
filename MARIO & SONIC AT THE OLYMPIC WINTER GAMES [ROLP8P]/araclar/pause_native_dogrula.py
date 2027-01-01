"""Independent RGB5A3 coordinates, locale geometry and glyph raster oracle."""
import csv,struct,hashlib,collections
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
WORK=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P'
SOURCE=WORK/'more_tls/files'
ALT=WORK/'pause_locale/files/csd/textures'
COUNTS={'csd/textures/commonPauseGameEndus.tls':8,'csd/textures/commonPauseTrainingus.tls':3,'csd/textures/CommonPauseHelpus.tls':5,'csd/textures/CommonInputHelpus.tls':4,'csd/textures/SelectDataus.tls':3,'csd/textures/SelectDataWindowus.tls':3,'csd/textures/TopMenuus.tls':4}
def rows(root):
 out=collections.defaultdict(list)
 with (root/'ceviri/pause_native.csv').open(encoding='utf8',newline='') as f:
  for r in csv.DictReader(f):out[r['path']].append(r)
 assert {p:len(rs) for p,rs in out.items()}==COUNTS
 return out
def native(b,i):
 magic,n,tab=struct.unpack_from('>III',b);assert magic==0x20af30 and i<n
 th,ph=struct.unpack_from('>II',b,tab+8*i);h,w,fmt,base=struct.unpack_from('>HHII',b,th);assert fmt==5 and not ph and w%4==h%4==0
 coords={}
 for tile in range(w*h//16):
  for pixel in range(16):
   x=tile%(w//4)*4+pixel%4;y=tile//(w//4)*4+pixel//4;coords[x,y]=base+tile*32+pixel*2
 return w,h,coords
def alpha(raw,j):
 v=int.from_bytes(raw[j:j+2],'big');return 255 if v>=32768 else ((v//4096)%8)*255//7
def box(b,coords,y0,y1):
 xy=[(x,y-y0) for (x,y),j in coords.items() if y0<=y<y1 and alpha(b,j)];assert xy
 return min(x for x,y in xy),min(y for x,y in xy),max(x for x,y in xy)+1,max(y for x,y in xy)+1
def verify(path,src,new,rs):
 assert len(src)==len(new) and len(rs)==COUNTS[path];allowed=set();count=0
 for r in rs:
  assert hashlib.sha256(src).hexdigest()==r['source_sha'] and r['EN']!=r['TR'];i,y0,y1=map(int,(r['texture'],r['y0'],r['y1']));w,h,coords=native(src,i);assert native(new,i)==(w,h,coords)
  x0,a,x1,b=box(src,coords,y0,y1);assert (x0,a,x1,b)==tuple(map(int,r['box'].split(',')))
  for l in ('fr','ge','it'):
   raw=(ALT/(Path(path).name[:-6]+l+'.tls')).read_bytes();assert hashlib.sha256(raw).hexdigest()==r[l+'_sha'];W,H,m=native(raw,i);assert (W,H)==(w,h) and box(raw,m,y0,y1)==tuple(map(int,r[l+'_box'].split(',')))
  font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if r['style'].startswith('upright') else 'C:/Windows/Fonts/arialbi.ttf',120);L,T,R,B=font.getbbox(r['TR'],stroke_width=12);q=Image.new('RGBA',(R-L+80,B-T+80));ImageDraw.Draw(q).text((40-L,40-T),r['TR'],font=font,fill='white',stroke_width=12,stroke_fill=tuple(map(int,r['border'].split(',')))+(255,));q=q.crop(q.getbbox());W,H=x1-x0,b-a;s=min(W/q.width,H/q.height);q=q.resize((min(W,round(q.width*s)),min(H,round(q.height*s))),Image.Resampling.LANCZOS);left=0 if r['style']=='upright' else W-q.width if r['style'].endswith('-right') else (W-q.width)//2;top=(H-q.height)//2
  n=0
  for y in range(a,b):
   for x in range(x0,x1):
    j=coords[x,y0+y];assert j not in allowed;allowed.update((j,j+1));X,Y=x-x0-left,y-a-top
    c=q.getpixel((X,Y)) if 0<=X<q.width and 0<=Y<q.height else (0,0,0,0);red,green,blue,A=c
    want=(32768|round(red*31/255)*1024|round(green*31/255)*32|round(blue*31/255)) if A>=250 else round(A*7/255)*4096|round(red*15/255)*256|round(green*15/255)*16|round(blue*15/255)
    qa=255 if want>=32768 else ((want//4096)%8)*255//7
    if not alpha(src,j) and not qa:expected=src[j:j+2]
    else:expected=want.to_bytes(2,'big')
    assert new[j:j+2]==expected;n+=expected!=src[j:j+2]
  assert n and box(new,coords,y0,y1)[0]>=x0 and box(new,coords,y0,y1)[2]<=x1;count+=n
 assert all(a==b or j in allowed for j,(a,b) in enumerate(zip(src,new)))
 return len(rs),count
