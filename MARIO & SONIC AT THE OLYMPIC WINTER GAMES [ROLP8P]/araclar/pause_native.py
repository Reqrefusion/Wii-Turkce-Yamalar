"""Native RGB5A3 isolated text cells in four verified localized pause/help atlases."""
import csv,hashlib,collections
from pathlib import Path
import native_editable as E
from PIL import Image,ImageDraw,ImageFont
import tls_ui as t
ROOT=Path(__file__).resolve().parents[1]
WORK=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P'
SOURCE=WORK/'more_tls/files'
ALT=WORK/'pause_locale/files/csd/textures'
COUNTS={'csd/textures/commonPauseGameEndus.tls':8,'csd/textures/commonPauseTrainingus.tls':3,'csd/textures/CommonPauseHelpus.tls':5,'csd/textures/CommonInputHelpus.tls':4,'csd/textures/SelectDataus.tls':3,'csd/textures/SelectDataWindowus.tls':3,'csd/textures/TopMenuus.tls':4}
def sha(b):return hashlib.sha256(b).hexdigest()
def tup(s):return tuple(map(int,s.split(',')))
def rows(root=ROOT):
 out=collections.defaultdict(list)
 with (root/'ceviri/pause_native.csv').open(encoding='utf8',newline='') as f:
  for r in csv.DictReader(f):out[r['path']].append(r)
 assert {p:len(rs) for p,rs in out.items()}==COUNTS
 return out
def label(r,w,h):
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if r['style'].startswith('upright') else 'C:/Windows/Fonts/arialbi.ttf',120);txt=r['TR'];stroke=12;L,T,R,B=font.getbbox(txt,stroke_width=stroke);q=Image.new('RGBA',(R-L+24,B-T+24));ImageDraw.Draw(q).text((12-L,12-T),txt,font=font,fill='white',stroke_width=stroke,stroke_fill=tup(r['border'])+(255,));q=q.crop(q.getbbox());s=min(w/q.width,h/q.height);return q.resize((min(w,round(q.width*s)),min(h,round(q.height*s))),Image.Resampling.LANCZOS)
def patch(path,raw,rs):
 out=bytearray(raw);count=0;seen=set()
 for r in rs:
  assert sha(raw)==r['source_sha'] and r['path']==path;i,y0,y1=map(int,(r['texture'],r['y0'],r['y1']));w,h,f,o=t.info(raw,i);assert f==5 and 0<=y0<y1<=h and not any((i,y) in seen for y in range(y0,y1));seen.update((i,y) for y in range(y0,y1));org=t.texture(raw,i).crop((0,y0,w,y1));x0,a,x1,b=org.getbbox();assert (x0,a,x1,b)==tup(r['box'])
  for l in ('fr','ge','it'):
   src=(ALT/(Path(path).name[:-6]+l+'.tls')).read_bytes();assert sha(src)==r[l+'_sha'];q=t.texture(src,i);assert q.size==(w,h) and q.crop((0,y0,w,y1)).getbbox()==tup(r[l+'_box'])
  def make():
   im=label(r,x1-x0,b-a);canvas=Image.new('RGBA',(x1-x0,b-a));canvas.paste(im,(0 if r['style']=='upright' else canvas.width-im.width if r['style'].endswith('-right') else (canvas.width-im.width)//2,(canvas.height-im.height)//2));return canvas
  canvas=E.get(raw,r,(x0,y0+a,x1,y0+b),make);changed=0
  for y in range(a,b):
   for x in range(x0,x1):
    c=canvas.getpixel((x-x0,y-a));old=org.getpixel((x,y));v=t.encode(c,f)
    if not old[3] and not t.decode(int.from_bytes(v,'big'),f)[3]:continue
    j=t.native_offset(x,y0+y,w,f,o);changed+=out[j:j+2]!=v;out[j:j+2]=v
  assert changed;count+=changed
 return bytes(out),count
def patches(root=ROOT,source=SOURCE):
 for path,rr in rows(root).items():
  raw=(source/path).read_bytes();new,n=patch(path,raw,rr);yield path,raw,new,len(rr),n
