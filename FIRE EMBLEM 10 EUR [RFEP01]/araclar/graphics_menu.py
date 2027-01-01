"""RFEP01 English-only pure-label native RGB5A3 TPL graphics."""
import csv,hashlib,struct,collections
import native_graphics_inputs as NI
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from font_tr import lz10,compress
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RFEP01/gfxsource/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def unpack(b,index):
 assert b[:4]==bytes.fromhex('0020af30')
 n,t=struct.unpack_from('>II',b,4);assert index<n
 hdr,pal=struct.unpack_from('>II',b,t+index*8);h,w,fmt,o=struct.unpack_from('>HHII',b,hdr)
 assert fmt==5 and pal==0 and w%4==h%4==0 and o+w*h*2<=len(b)
 return w,h,o
def rgb5a3_decode(v):
 if v&0x8000:return tuple(round(x*255/31) for x in ((v>>10)&31,(v>>5)&31,v&31))+(255,)
 return tuple(x*17 for x in ((v>>8)&15,(v>>4)&15,v&15))+(round((v>>12)*255/7),)
def rgb5a3_encode(r,g,b,a):
 if a>=238:return 0x8000|round(r*31/255)<<10|round(g*31/255)<<5|round(b*31/255)
 if a<18:return 0
 return round(a*7/255)<<12|round(r/17)<<8|round(g/17)<<4|round(b/17)
def decode(raw,w,h):
 im=Image.new('RGBA',(w,h));p=im.load();o=0
 for y in range(0,h,4):
  for x in range(0,w,4):
   for yy in range(y,y+4):
    for xx in range(x,x+4):p[xx,yy]=rgb5a3_decode(int.from_bytes(raw[o:o+2],'big'));o+=2
 assert o==len(raw)
 return im
def encode(im):
 w,h=im.size;p=im.load();out=bytearray()
 for y in range(0,h,4):
  for x in range(0,w,4):
   for yy in range(y,y+4):
    for xx in range(x,x+4):out+=rgb5a3_encode(*p[xx,yy]).to_bytes(2,'big')
 return bytes(out)
def make_line(src,text,box,kind):
 x,y,X,Y=box; w,h=src.size
 old=src.crop(box);bb=old.getchannel('A').getbbox();assert bb
 x0,y0,x1,y1=bb;x0+=x;x1+=x;y0+=y;y1+=y
 font=ImageFont.truetype('C:/Windows/Fonts/'+('timesbd.ttf' if kind=='chapter' else 'arialbd.ttf'),100)
 z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+8,z[3]-z[1]+8));ImageDraw.Draw(mask).text((4-z[0],4-z[1]),text,font=font,fill=255)
 mask=mask.crop(mask.getbbox())
 sh=2 if kind=='chapter' else 1
 scale=min((X-x-2*sh)/mask.width,(y1-y0-sh)/mask.height)
 nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale))
 if kind=='menu' and text=='Tamamlandı':
  # Keep readability rather than shrinking height excessively: a horizontal fit.
  nh=max(nh,y1-y0-sh);nw=min(X-x-sh,nw)
 mask=mask.resize((nw,nh),Image.Resampling.LANCZOS)
 ox=x+(X-x-nw-sh)//2 if kind=='chapter' else max(x,x0)
 if ox+nw+sh>X:ox=X-nw-sh
 oy=y0+(y1-y0-nh-sh)//2
 canvas=Image.new('RGBA',(w,h));shadow=Image.new('RGBA',mask.size,(0,0,0,0));shadow.putalpha(mask);canvas.alpha_composite(shadow,(ox+sh,oy+sh))
 # Native green chapter lettering; gold file-menu lettering. Keep the source
 # foreground hue, using a gentle vertical gradient derived from its opaque colors.
 bright=collections.Counter((R,G,B) for R,G,B,A in old.getdata() if A>=238 and max(R,G,B)>75)
 assert bright
 base=bright.most_common(1)[0][0]
 ink=Image.new('RGBA',mask.size);ip=ink.load();mp=mask.load()
 for yy in range(nh):
  f=1.06-.15*yy/max(1,nh-1)
  for xx in range(nw):
   ip[xx,yy]=tuple(max(0,min(255,round(c*f))) for c in base)+(mp[xx,yy],)
 canvas.alpha_composite(ink,(ox,oy));assert canvas.getchannel('A').getbbox()
 return canvas
def render(src,tr,kind):
 if kind=='chapter':
  assert src.size==(480,160)
  top,bottom=tr.split('\n')
  im=make_line(src,top,(0,0,480,80),kind)
  im.alpha_composite(make_line(src,bottom,(0,80,480,160),kind));return im
 assert kind=='menu' and src.size in [(40,16),(64,16)] and '\n' not in tr
 return make_line(src,tr,(0,0,*src.size),kind)
def build_graphics(root=ROOT,source=SOURCE):
 rows=list(csv.DictReader((root/'ceviri/graphics_labels.csv').open(encoding='utf8',newline='')));assert len(rows)==46
 groups=collections.defaultdict(list)
 for row in rows:groups[row['path']].append(row)
 out={}
 for path,rs in groups.items():
  packed=(source/path).read_bytes();raw=lz10(packed);new=bytearray(raw)
  assert all(sha(packed)==q['source_sha256'] for q in rs)
  for q in rs:
   w,h,o=unpack(raw,int(q['index']));assert (w,h)==(int(q['width']),int(q['height']))
   old=raw[o:o+w*h*2];assert sha(old)==q['texture_sha256']
   im=decode(old,w,h);result=encode(NI.expected('title',q,old,lambda:render(im,q['TR'],q['kind'])));assert len(result)==len(old) and result!=old
   new[o:o+len(old)]=result
  out[path]=compress(bytes(new))
  assert lz10(out[path])==bytes(new)
 assert len(out)==44
 return out
