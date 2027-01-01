'''Native WiiStrap warning text changes via fixed-size CMPR subblocks.'''
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,hashlib,struct,collections,os

ROOT=Path(__file__).resolve().parents[1]
PREFIX='LOW/Frontend/I_ADV_WiiStrap_MI'
PATHS=(PREFIX+'.afp',PREFIX+'.afr',PREFIX+'__ENG.afp',PREFIX+'__ENG.afr')
SOURCE_SHA={
 PATHS[0]:'dde12c3ff66d7cd0946cf67f59e8cc901086c8b1eb20133349c0c3076771659d',
 PATHS[1]:'0fa95268cdcf4f6511356cc8cdb706421ba6c77af1ab4b5992cc4e2e707dbeba',
 PATHS[2]:'34872b0d6d938f1d90c6a001b292c683eaa09c1f2a79ead6618abd2a2e7bd8ee',
 PATHS[3]:'0fa95268cdcf4f6511356cc8cdb706421ba6c77af1ab4b5992cc4e2e707dbeba'}
TEXTURE_SHA=('d30fc9f8d3b2d47d9bf1318a0e9031f5fa2fcdf741a8ca510f4d62151df09673','f4fd0de112caceabaeaaea26bd20a1ece2982f14c324df4077f1f6c65969240f')
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(root=ROOT):
 with (root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:
  out=list(csv.DictReader(f))
 assert len(out)==4 and {(int(r['texture']),r['region']) for r in out}=={(0,'body'),(1,'body'),(0,'footer'),(1,'footer')}
 assert out[2]['TR']==out[3]['TR']
 return out
def locations(path,data):
 assert sha(data)==SOURCE_SHA[path]
 off=(544,131680) if path.endswith('.afp') else (160,131296)
 result=[]
 for k,p in enumerate(off):
  assert data[p:p+20]==bytes.fromhex('0020af30000000010000000c0000001400000000')
  h,w,f,z=struct.unpack_from('>HHII',data,p+20);assert (h,w,f,z)==(512,512,14,64)
  start=p+z;end=start+131072;assert sha(data[start:end])==TEXTURE_SHA[k];result.append((start,end))
 return result

def color(v):return ((v>>11)*255//31,(v>>5&63)*255//63,(v&31)*255//31)
def palette(a,b):
 r,s=color(a),color(b);mix=lambda n,k:tuple((n*x+(k-n)*y)//k for x,y in zip(r,s))
 return [r,s,mix(2,3),mix(1,3)] if a>b else [r,s,mix(1,2),None]
def block_positions():
 p=0
 for y in range(0,512,8):
  for x in range(0,512,8):
   for dx,dy in ((0,0),(4,0),(0,4),(4,4)):
    yield x+dx,y+dy,p;p+=8
def decode(q):
 assert len(q)==131072;im=Image.new('RGB',(512,512));pixels=im.load()
 for x,y,k in block_positions():
  a,b,z=struct.unpack_from('>HHI',q,k);c=palette(a,b)
  if a<=b:
   assert not any(((z>>(30-2*i))&3)==3 for i in range(16)),'transparent input in opaque strap texture'
  for j in range(16):pixels[x+j%4,y+j//4]=c[(z>>(30-2*j))&3]
 return im
def rgb565(c):return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def pack_block(pix):
 light=max(pix,key=sum);dark=min(pix,key=sum);a,b=sorted((rgb565(light),rgb565(dark)),reverse=True)
 colors=palette(a,b);z=0
 for v in pix:
  idx=min(range(4 if a>b else 3),key=lambda i:sum((v[k]-colors[i][k])**2 for k in range(3)));z=(z<<2)|idx
 return struct.pack('>HHI',a,b,z)
def rectangle(r):
 v=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));assert all(x%4==0 for x in v) and 0<=v[0]<v[2]<=512 and 0<=v[1]<v[3]<=512
 return v
def in_roi(x,y,r):return r[0]<=x and r[1]<=y and x+4<=r[2] and y+4<=r[3]
def text_image(src,rs):
 dst=src.copy();draw=ImageDraw.Draw(dst);source=src.load()
 for r in rs:
  rect=rectangle(r);x,y,X,Y=rect;style=r['style'];assert style in ('gray','blue')
  # Every 4x4 block containing warm-colored controller art is left byte-exact.
  protected=set()
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    if any(R>g+5 and R>b+5 for R,g,b in src.crop((xx,yy,xx+4,yy+4)).getdata()):
     assert style=='blue' and yy==364 and not any(g>R+20 and b>R+20 for R,g,b in src.crop((xx,yy,xx+4,yy+4)).getdata())
     protected.add((xx,yy))
  draw.rectangle((x,y,X-1,Y-1),fill='white')
  for xx,yy in protected:dst.paste(src.crop((xx,yy,xx+4,yy+4)),(xx,yy))
  color=(0,170,213) if style=='blue' else (106,105,106)
  fontname='arialbd.ttf' if style=='blue' else 'arial.ttf';size=int(r['size']);lines=r['TR'].split('\n')
  # Actual ink bbox is fitted inside source text field, with room for Turkish diacritics.
  while True:
   font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/fontname),size)
   bounds=[font.getbbox(t) for t in lines];pitch=size+4
   if max(q[2]-q[0] for q in bounds)<=X-x-4 and (len(lines)-1)*pitch+max(q[3]-q[1] for q in bounds)<=Y-y-4:break
   size-=1;assert size>=12
  px=x+2;py=y+(5 if style=='blue' else 3)
  for t,b in zip(lines,bounds):
   assert py+(b[3]-b[1])<=Y
   draw.text((px-b[0],py-b[1]),t,font=font,fill=color);py+=pitch
  for xx,yy in protected:assert dst.crop((xx,yy,xx+4,yy+4)).tobytes()==src.crop((xx,yy,xx+4,yy+4)).tobytes()
 return dst

def patch_texture(q,rs,capture=None):
 assert len(rs)==2;src=decode(q)
 if capture is None:
  from font_varliklari import strap_image
  dst=strap_image(q,src,rs)
 else:
  dst=text_image(src,rs);capture(src,dst,rs)
 old=src.load();new=dst.load();out=bytearray(q);rects=[rectangle(r) for r in rs]
 for x,y,k in block_positions():
  if not any(in_roi(x,y,rect) for rect in rects):continue
  pix=[new[x+j%4,y+j//4] for j in range(16)]
  if any(c!=old[x+j%4,y+j//4] for j,c in enumerate(pix)):out[k:k+8]=pack_block(pix)
 assert bytes(out)!=q
 return bytes(out)

def patch(path,data,root=ROOT):
 loc=locations(path,data);rr=rows(root);out=bytearray(data)
 for i,(p,q) in enumerate(loc):
  out[p:q]=patch_texture(data[p:q],[r for r in rr if int(r['texture'])==i])
 assert len(out)==len(data);return bytes(out)
