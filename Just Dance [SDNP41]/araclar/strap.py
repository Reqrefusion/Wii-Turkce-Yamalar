"""Just Dance English safety warning: exact RGB5A3 pixel edits only.
No palette, header, image padding, original artwork or other locales modified.
"""
import csv,struct,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SDNP41/strap/DATA/files'
NAMES=('strapA0.tpl','strapA0_16x9.tpl','strapA7.tpl','strapA7_16x9.tpl')
def geom(b):
 assert b[:12]==bytes.fromhex('0020af30000000010000000c')
 hdr,pal=struct.unpack_from('>II',b,12);assert pal==0
 h,w,fmt,o=struct.unpack_from('>HHII',b,hdr);W=(w+3)&~3;H=(h+3)&~3
 assert fmt==5 and h==480 and w in (640,854) and o+W*H*2==len(b)
 return w,h,W,H,o
def at(W,o,x,y):return o+32*((y//4)*(W//4)+x//4)+2*((y%4)*4+x%4)
def decode(v):
 assert v&0x8000
 return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31)
def enc(c):
 return 0x8000|round(c[0]*31/255)<<10|round(c[1]*31/255)<<5|round(c[2]*31/255)
def render(r,box):
 x0,y0,x1,y1=box;im=Image.new('RGB',(x1-x0,y1-y0),'white');draw=ImageDraw.Draw(im)
 grey=r['kind']=='grey';fg=(90,90,90) if grey else (0,172,222)
 fontpath='C:/Windows/Fonts/arial.ttf' if grey else 'C:/Windows/Fonts/arialbd.ttf'
 lines=r['TR'].split('\n');assert len(lines)==(2 if grey else 3)
 lx=4;ly=5 if grey else 1
 for size in range(21 if grey else 24,15,-1):
  ft=ImageFont.truetype(fontpath,size);step=25 if grey else 26
  if max(ft.getlength(t) for t in lines)<=im.width-lx-4 and ly+(len(lines)-1)*step+max(ft.getbbox(t)[3]-ft.getbbox(t)[1] for t in lines)<=im.height-1:break
 assert size>=16
 for i,t in enumerate(lines):draw.text((lx,ly+i*step-ft.getbbox(t)[1]),t,fill=fg,font=ft)
 return im
def build_strap(root=ROOT,source=SOURCE):
 from sdk_assets import strap_apply
 rows=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
 return {'/files/'+name:strap_apply((source/name).read_bytes(),[r for r in rows if r['file']==name]) for name in NAMES}
def build_strap_procedural(root=ROOT,source=SOURCE):
 rows=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')));assert len(rows)==8
 out={}
 for name in NAMES:
  original=(source/name).read_bytes();result=bytearray(original);w,h,W,H,o=geom(original)
  selected=[r for r in rows if r['file']==name];assert {r['kind'] for r in selected}=={'grey','blue'}
  for r in selected:
   assert hashlib.sha256(original).hexdigest()==r['source_sha256']
   box=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));x0,y0,x1,y1=box
   assert 0<=x0<x1<=w and 0<=y0<y1<=h
   im=render(r,box)
   for y in range(y0,y1):
    for x in range(x0,x1):
     j=at(W,o,x,y);v=struct.unpack_from('>H',original,j)[0];R,G,B=decode(v)
     if r['kind']=='grey':assert R==G==B
     else:assert R<=G<=B
     struct.pack_into('>H',result,j,enc(im.getpixel((x-x0,y-y0))))
  assert len(result)==len(original) and result!=original
  out['/files/'+name]=bytes(result)
 assert out['/files/strapA0.tpl']==out['/files/strapA7.tpl'] and out['/files/strapA0_16x9.tpl']==out['/files/strapA7_16x9.tpl']
 return out
