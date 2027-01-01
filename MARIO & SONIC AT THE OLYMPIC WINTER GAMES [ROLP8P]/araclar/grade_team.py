"""Four independent native training text layers, with source-matched gradient and IA4 masks."""
import csv,struct,hashlib,collections
from pathlib import Path
from functools import lru_cache
import native_editable as E
from PIL import Image,ImageDraw,ImageFont
import grade_ci8 as ci8,tls_ui as tls
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ci8.SOURCE
ALT=ci8.WORK/'grade_team_locale/files/csd/textures'
PATH='csd/textures/GradeTeamus.tls'
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(root=ROOT):
 with (root/'ceviri/grade_team.csv').open(encoding='utf8',newline='') as f:rr=list(csv.DictReader(f))
 assert [int(r['texture']) for r in rr]==[8,9,10,11] and all(r['path']==PATH for r in rr)
 assert rr[0]['TR']==rr[1]['TR'] and rr[2]['TR']==rr[3]['TR']
 return rr
def image(b,i):
 fmt=struct.unpack_from('>I',b,struct.unpack_from('>I',b,12+8*i)[0]+4)[0]
 return ci8.texture(b,i) if fmt==9 else tls.texture(b,i)
def box(s):return tuple(map(int,s.split(',')))
def proof(r,raw):
 i=int(r['texture']);assert sha(raw)==r['source_sha'] and image(raw,i).getbbox()==box(r['box'])
 for l in ('fr','ge','it'):
  b=(ALT/f'GradeTeam{l}.tls').read_bytes();im=image(b,i);assert sha(b)==r[l+'_sha'] and im.size==image(raw,i).size and im.getbbox()==box(r[l+'_box'])
def raster(r,org):
 x0,y0,x1,y1=box(r['box']);w,h=x1-x0,y1-y0
 font=ImageFont.truetype('C:/Windows/Fonts/arialbi.ttf',120);txt=r['TR'];stroke=5;L,T,R,B=font.getbbox(txt,stroke_width=stroke)
 masks=[]
 for sw in (stroke,0):
  q=Image.new('L',(R-L+20,B-T+20));ImageDraw.Draw(q).text((10-L,10-T),txt,font=font,fill=255,stroke_width=sw,stroke_fill=255);masks.append(q)
 area=masks[0].getbbox();masks=[q.crop(area) for q in masks];s=min(w/masks[0].width,h/masks[0].height);size=(min(w,round(masks[0].width*s)),min(h,round(masks[0].height*s)));outer,inner=[q.resize(size,Image.Resampling.LANCZOS) for q in masks]
 img=Image.new('RGBA',(w,h));mask=int(r['texture'])%2
 for y in range(size[1]):
  yy=(h-size[1])//2+y;orig_y=y0+yy
  hist=collections.Counter(org.getpixel((x,orig_y))[:3] for x in range(x0,x1) if org.getpixel((x,orig_y))[3]==255 and org.getpixel((x,orig_y))[:3]!=(255,255,255))
  c=hist.most_common(1)[0][0] if hist else (255,255,255)
  for x in range(size[0]):
   a=outer.getpixel((x,y));b=min(a,inner.getpixel((x,y)))
   if not a:continue
   color=(255,255,255, max(0,a-round(b*153/255))) if mask else tuple(round((255*(a-b)+c[j]*b)/a) for j in range(3))+(a,)
   img.putpixel(((w-size[0])//2+x,yy),color)
 return img
def patch(raw,rr):
 out=bytearray(raw);total=0
 for r in rr:
  proof(r,raw);i=int(r['texture']);org=image(raw,i);x0,y0,x1,y1=box(r['box']);img=E.get(raw,r,(x0,y0,x1,y1),lambda:raster(r,org))
  if i==10:
   w,h,o,pal=ci8.info(raw,i);clear=next(j for j,c in enumerate(pal) if c[3]==0)
   @lru_cache(None)
   def enc(c):
    if not c[3]:return bytes([clear])
    return bytes([min(range(256),key=lambda j:sum((pal[j][k]*pal[j][3]-c[k]*c[3])**2 for k in range(3))+(255*(pal[j][3]-c[3]))**2)])
   def off(x,y):return ci8.at(w,o,x,y)
  else:
   w,h,f,o=tls.info(raw,i)
   def off(x,y):return tls.native_offset(x,y,w,f,o)
   def enc(c):return tls.encode(c,f)
  changed=0
  for y in range(y0,y1):
   for x in range(x0,x1):
    c=img.getpixel((x-x0,y-y0));old=org.getpixel((x,y))
    if not c[3] and not old[3]:continue
    j=off(x,y);v=enc(c)
    alpha=pal[v[0]][3] if i==10 else tls.decode(int.from_bytes(v,'big'),f)[3]
    if not old[3] and not alpha:continue
    changed+=out[j:j+len(v)]!=v;out[j:j+len(v)]=v
  assert changed;total+=changed
 return bytes(out),total
def patches(root=ROOT,source=SOURCE):
 raw=(source/PATH).read_bytes();rr=rows(root);new,n=patch(raw,rr);yield PATH,raw,new,len(rr),n
