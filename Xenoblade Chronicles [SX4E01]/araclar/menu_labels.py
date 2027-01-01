"""In-place English menu raster label localization; fixed native TPL format/size.
Only visually inventoried textures with exact source SHA and edit region are replaced.
The original palettes, headers, padding, U8 layout and untouched pixels stay exact.
"""
import csv,hashlib,struct,collections,math,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from menu_audit import archives,tpl_header,decode_tpl,palette,SOURCE,TARGET
ROOT=Path(__file__).resolve().parents[1]
FONTDIR=Path('C:/Windows/Fonts')
FONTS={'hud':'arialbd.ttf','craft':'comic.ttf','skill':'georgia.ttf'}
def sha(b):return hashlib.sha256(b).hexdigest()
def render_label(b,r):
 if os.environ.get("SX4E01_RENDER_GENERATED")!="1":
  from grafik_varliklari import menu_install
  return menu_install(b,r)
 w,h,f,o,p=tpl_header(b);im=decode_tpl(b);box=tuple(map(int,r['roi'].split(',')));x,y,X,Y=box
 assert 0<=x<X<=w and 0<=y<Y<=h
 crop=im.crop(box);style=r['style'];glow=bool(int(r['glow']));text=r['TR'].replace('\r\n','\n').replace('\r','\n')
 assert text
 A=crop.getchannel('A') if f not in (0,1) else crop.getchannel('R')
 thresh=150 if f==9 and r['id']=='115' else 16
 bounds=A.point(lambda p:255 if p>thresh else 0).getbbox()
 assert bounds
 l,t,rr,bb=bounds;cw,ch=crop.size
 # Use available width as original label sometimes requires more room in TR,
 # preserve source vertical placement and approximate height.
 height=min(ch-2,max(8,bb-t));width=min(cw-2,max(rr-l,cw-4))
 margin=1 if glow else 0
 S=4
 fontpath=FONTDIR/FONTS[style];fontpath.exists() or (_ for _ in ()).throw(FileNotFoundError(fontpath))
 st=0 if f in (0,1) and not glow else 1
 if glow:st=2
 for px in range(max(9,height*2),4,-1):
  font=ImageFont.truetype(str(fontpath),px*S)
  probe=ImageDraw.Draw(Image.new('L',(1,1)))
  bounds2=probe.multiline_textbbox((0,0),text,font=font,stroke_width=st*S,spacing=0,align='center')
  tw,th=math.ceil(bounds2[2]-bounds2[0]),math.ceil(bounds2[3]-bounds2[1])
  if tw<=(width-2*margin)*S/0.68 and th<=(height-2*margin)*S:break
 assert th<=ch*S,(r['id'],text)
 bg=(0,0,0,0)
 if r['id']=='115':bg=collections.Counter(crop.getdata()).most_common(1)[0][0]
 dest=Image.new('RGBA',(cw*S,ch*S),bg)
 if f in (0,1):dest=Image.new('RGBA',(cw*S,ch*S),(0,0,0,255))
 fill=(255,255,255,255);stroke=(0,0,0,255)
 if f==9:
  if r['id'] in ('74','251'):fill=(255,170,17,145);stroke=(85,34,0,218)
  elif r['id']=='115':fill=(238,230,205,255);stroke=(34,34,34,255)
  elif r['id'].split('.')[0]=='223':fill=(230,189,57,255);stroke=(41,32,24,255)
  elif r['id']=='227':fill=(255,222,131,255);stroke=(41,24,0,255)
  elif r['id']=='228':fill=(255,205,180,255);stroke=(49,32,0,255)
 if f in (0,1) or glow:stroke=fill
 # Rasterize the label independently and condense long Turkish words horizontally
 # rather than shrinking the glyph height to unreadable dimensions.
 label=Image.new('RGBA',(tw,th),(0,0,0,0))
 ImageDraw.Draw(label).multiline_text((-bounds2[0],-bounds2[1]),text,font=font,fill=fill,stroke_width=st*S,stroke_fill=stroke,spacing=0,align='center')
 fit=min(tw,(width-2*margin)*S)
 if fit<tw:label=label.resize((fit,th),Image.Resampling.LANCZOS)
 at=((cw*S-label.width)//2,round((t+bb)*S/2-th/2))
 at=(at[0],min(max(at[1],0),ch*S-th))
 dest.alpha_composite(label,at)
 if glow:dest=dest.filter(ImageFilter.GaussianBlur(0.9*S))
 dest=dest.resize((cw,ch),Image.Resampling.LANCZOS)
 # Replace region, not blend with the old text.
 im.paste(dest,(x,y))
 return encode_region(b,im,box)
def encode_region(b,im,box):
 w,h,f,o,p=tpl_header(b);assert f in (0,1,2,3,9)
 tw,th,size={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),9:(8,4,32)}[f]
 q=bytearray(b);pal=palette(b,p) if f==9 else None;cache={}
 x0,y0,x1,y1=box
 for y in range(0,h,th):
  for x in range(0,w,tw):
   for j in range(tw*th):
    xx=x+j%tw;yy=y+j//tw
    if not (x0<=xx<x1 and y0<=yy<y1):continue
    r,g,bl,a=im.getpixel((xx,yy));v=(r+g+bl)//3
    if f==0:
     k=o+j//2;sh=4 if j%2==0 else 0;q[k]=(q[k]&~(15<<sh))|((round(v/17)&15)<<sh)
    elif f==1:q[o+j]=v
    elif f==2:q[o+j]=(round(a/17)<<4)|round(v/17)
    elif f==3:q[o+2*j:o+2*j+2]=bytes([a,v])
    elif f==9:
     key=(r,g,bl,a)
     if key not in cache:cache[key]=min(range(len(pal)),key=lambda k:sum((u-vv)**2 for u,vv in zip(key,pal[k]))+2*(a-pal[k][3])**2)
     q[o+j]=cache[key]
   o+=size
 assert len(q)==len(b)
 return bytes(q)
def inventory(root,source):
 rows=list(csv.DictReader((root/'ceviri/menu_labels.csv').open(encoding='utf8',newline='')))
 d=(source/TARGET).read_bytes();ar={x:e for x,e,_ in archives(d)}
 from bdat_codec import u8
 seen=set()
 for r in rows:
  x=int(r['block']);assert x in ar
  key=(x,r['name']);assert key not in seen;seen.add(key)
  _,p,l=u8(d[x:ar[x]])[r['name']];b=d[x+p:x+p+l]
  assert sha(b)==r['sha256'] and tpl_header(b)[:3]==tuple(int(r[k]) for k in ('w','h','fmt'))
  yield r,x+p,b
def build_menu(root=ROOT,source=SOURCE):
 d=(source/TARGET).read_bytes();out=bytearray(d)
 for r,off,b in inventory(root,source):
  patch=render_label(b,r);assert len(patch)==len(b) and patch!=b
  out[off:off+len(b)]=patch
 from tutorial_labels import overlay_tutorials
 return {TARGET:overlay_tutorials(root,source,bytes(out))}
if __name__=='__main__':
 d=build_menu()[TARGET];print(len(d),sha(d))
