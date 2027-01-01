"""Translate isolated English Wii safety text; keep all other native pixels."""
import csv,hashlib,struct,subprocess
from collections import Counter
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from strap_codec import cmpr_decode,cmpr_encode
import lz77
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/native_ui'
PATH='files/lyt/strap/Main.US_ENG.arc.cmp'
DIGEST='ed42a1f334073a57dadd15de00bb52a84865656c7875379bd2561d7f33d821ef'
def sha(b):return hashlib.sha256(b).hexdigest()
def rows():return list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8',newline='')))
def acquire():
 if (SOURCE/PATH).is_file():return
 import yama_uret as Y
 SOURCE.mkdir(parents=True,exist_ok=True)
 subprocess.run([str(Y.WIT),'extract',str(Y.WBFS),'--dest',str(SOURCE),'--overwrite','--files','+/'+PATH,'--files','+/sys/fst.bin'],check=True)
def geometries(r):return tuple(int(r[k]) for k in ('x0','y0','x1','y1'))
def font_for(lines,w,h,style):
 family='arialbd.ttf' if style in ('blue','white') else 'arial.ttf'
 for size in range(24,10,-1):
  f=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/'+family),size)
  boxes=[f.getbbox(x,stroke_width=2 if style=='white' else 0) for x in lines]
  lineh=max(y1-y0 for x0,y0,x1,y1 in boxes)+2
  if max(x1-x0 for x0,y0,x1,y1 in boxes)<=w-4 and len(lines)*lineh<=h-2:return f,boxes,lineh
 raise ValueError('Text overflow')
def image_text(im,r):
 x0,y0,x1,y1=geometries(r);style=r['style'];lines=r['TR'].splitlines()
 region=im.crop((x0,y0,x1,y1));w,h=region.size
 if style=='white':
  bg=(0,0,0,0);fg=(255,255,255,255)
 else:
  bg=Counter(region.getdata()).most_common(1)[0][0];assert bg[:3]==(255,255,255) and bg[3]==255
  if style=='gray':
   assert all(a==255 and max(c)-min(c)<=12 for *c,a in region.getdata()),r
   fg=(90,90,90,255)
  else:
   assert all(a==255 and (max(c)-min(c)<=12 or c[0]<=c[1]+10 and c[0]<=c[2]+10) for *c,a in region.getdata()),r
   fg=(0,171,212,255)
 canvas=Image.new('RGBA',(w,h),bg);draw=ImageDraw.Draw(canvas)
 ft,boxes,lh=font_for(lines,w,h,style);y=(h-lh*len(lines))//2
 for line,box in zip(lines,boxes):
  x=(w-(box[2]-box[0]))//2 if style=='white' else 2
  draw.text((x-box[0],y-box[1]),line,font=ft,fill=fg,stroke_width=2 if style=='white' else 0,stroke_fill=(0,0,0,255));y+=lh
 im.paste(canvas,(x0,y0))
def ia4decode(b,w,h):
 out=Image.new('RGBA',(w,h));px=out.load();i=0
 for y in range(0,h,4):
  for x in range(0,w,8):
   for yy in range(4):
    for xx in range(8):
     q=b[i];i+=1;v=(q&15)*17;px[x+xx,y+yy]=(v,v,v,(q>>4)*17)
 assert i==len(b);return out
def ia4encode(im):
 w,h=im.size;px=im.load();out=bytearray()
 for y in range(0,h,4):
  for x in range(0,w,8):
   for yy in range(4):
    for xx in range(8):
     r,g,b,a=px[x+xx,y+yy];assert r==g==b;out.append(((a+8)//17<<4)|((r+8)//17))
 return bytes(out)
def patch_tpl(b,spec):
 from bitmap_assets import strap
 return strap(b,spec)

def patch_tpl_procedural(b,spec):
 h,w,fmt,off=struct.unpack_from('>HHII',b,20);assert off==64 and all(sha(b)==r['sha'] for r in spec)
 src=b[off:]
 if fmt==14:
  im=cmpr_decode(src,w,h)
  for r in spec:image_text(im,r)
  coded=cmpr_encode(im);out=bytearray(src)
  for y in range(0,h,8):
   for x in range(0,w,8):
    for j,(dy,dx) in enumerate(((0,0),(0,4),(4,0),(4,4))):
     a,c=x+dx,y+dy
     if any(x0<=a and a+4<=x1 and y0<=c and c+4<=y1 for x0,y0,x1,y1 in map(geometries,spec)):
      offset=((y//8)*(w//8)+x//8)*32+j*8;out[offset:offset+8]=coded[offset:offset+8]
 elif fmt==2:
  assert len(spec)==1 and geometries(spec[0])==(0,0,w,h)
  im=ia4decode(src,w,h);image_text(im,spec[0]);out=ia4encode(im)
 else:raise ValueError(fmt)
 assert len(src)==len(out) and src!=out
 return b[:off]+bytes(out)
def build(yama):
 acquire();z=(SOURCE/PATH).read_bytes();assert sha(z)==DIGEST
 a=lz77.ac(z);assert sha(a)=='07ffe6ec0addef624daef2d7db605633104d6435534a1521c22b5c081004b4e9'
 root=struct.unpack_from('>I',a,4)[0];n=struct.unpack_from('>I',a,root+8)[0];names=root+n*12
 out=bytearray(a);found=set();spec=rows()
 for i in range(1,n):
  t,o,l=struct.unpack_from('>III',a,root+i*12)
  if t>>24:continue
  at=names+(t&0xffffff);name=a[at:a.index(0,at)].decode('ascii');rs=[r for r in spec if r['member']==name]
  if not rs:continue
  out[o:o+l]=patch_tpl(a[o:o+l],rs);found.add(name)
 assert found=={r['member'] for r in spec}
 dst=yama/'riivolution/S72E01'/PATH;dst.parent.mkdir(parents=True,exist_ok=True);encoded=lz77.sikistir_lz11(bytes(out));assert lz77.ac(encoded)==out;dst.write_bytes(encoded)
