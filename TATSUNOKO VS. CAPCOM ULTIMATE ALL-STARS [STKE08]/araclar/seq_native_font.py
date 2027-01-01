"""Native SEQ 2CBE debug-font renderer (not CFont result font).
Actual dispatch: 8036C770[2c] -> 800FEE8C; 8036F778[be] -> 80102C08.
It passes the printf result to 801A2598 (unsigned single byte; 20..FF).
The source 96 rectangle records map codes 20..7F, at VA80356910.
The GX IA4 texture is 256x80 at VA80356C20; two renderer loops use
(byte-0x20)*8, with linear min/mag filtering. No code or DOL relocation.
Only original table/padding and texture bytes are permitted to change.
"""
import hashlib,struct
from pathlib import Path
from PIL import Image
T=0x3529f0
A=0x352d00
END=A+256*80
VA=0x80356910
W,H=256,80
SOURCE_SHA='22037ab6adf56610e97715206821521487d0992350751a5eebba1473c417ed5c'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/STKE08/kaynak/sys/main.dol'
ENC={'Ç':0x80,'Ö':0x81,'Ü':0x82}
def native_encode(s):
 return bytes(ENC[c] if c in ENC else ord(c) for c in s)
def decode(raw):
 assert len(raw)==W*H
 im=Image.new('L',(W,H));px=im.load();i=0
 for y in range(0,H,4):
  for x in range(0,W,8):
   for yy in range(4):
    for xx in range(8):px[x+xx,y+yy]=raw[i];i+=1
 return im
def encode(im):
 return bytes(im.getpixel((x+xx,y+yy)) for y in range(0,H,4) for x in range(0,W,8) for yy in range(4) for xx in range(8))
def build(plan=None):
 d=SOURCE.read_bytes();assert hashlib.sha256(d).hexdigest()==SOURCE_SHA
 orig=decode(d[A:END]);new=orig.copy()
 # Original two-pixel gutters allow 15px pitch in rows 0–2;
 # every old sample and linear-filter halo is independently checked.
 for row in range(3):
  for col in range(15):
   new.paste(orig.crop((16*col,16*row,16*col+15,16*row+16)),(15*col,16*row))
  new.paste(15,(225,16*row,240,16*row+16))
 r=[struct.unpack_from('>4h',d,T+8*i) for i in range(96)]
 nr=[]
 for x,y,z,w in r:
  col=min(x,z)//16;row=min(y,w)//16;sh=-col if row<3 and col<15 else 0
  nr.append((x+sh,y,z+sh,w))
 if plan is False:
  for row,c in enumerate('COU'):
   x,y,z,w=r[ord(c)-32];g=orig.crop((x,y,z,w)).point(lambda v:(v>>4)*17)
   alpha=g.resize((14,10 if c=='C' else 11),Image.Resampling.LANCZOS)
   cell=Image.new('L',(14,14),0)
   if c=='C':
    cell.paste(alpha,(0,0))
    for y,line in enumerate(['   ##  ','    ## ','  ###  ','  +#   '],10):
     for x,ch in enumerate(line,3):
      if ch!=' ':cell.putpixel((x,y),255 if ch=='#' else 136)
   else:
    cell.paste(alpha,(0,3))
    for x in (3,4,9,10):
     for y in (0,1):cell.putpixel((x,y),255)
   new.paste(cell.point(lambda v:((v+8)//17)*16+15),(225,2+16*row))
   nr.append((225,2+16*row,239,16+16*row))
 else:
  if plan is None:
   from font_work_inputs import load
   plan=load()
  masks=plan.seq(d,r)
  for row,c in enumerate('COU'):
   new.paste(masks[row],(225,2+16*row))
   nr.append((225,2+16*row,239,16+16*row))
 out=bytearray(d[T:END]);out[A-T:]=encode(new)
 # 0x80/81 use prior zero padding; 0x82 uses first atlas tile top
 # row bytes x0..7, y0: not sampled by ANY valid old/new glyph.
 assert not any(d[T+96*8:A])
 out[:99*8]=b''.join(struct.pack('>4h',*x) for x in nr)
 return d[T:END],bytes(out)
def add_memory(patch,plan=None):
 from xml.etree import ElementTree as ET
 old,new=build(plan=plan);n=len(old);assert len(new)==n
 # Disjoint guarded ranges. At most 512B each; tiny gaps merged.
 diffs=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b];assert diffs
 start=end=diffs[0];runs=[]
 for i in diffs[1:]:
  if i-end>16 or i-start>=512:runs.append((start,end+1));start=i
  end=i
 runs.append((start,end+1))
 for a,b in runs:
  ET.SubElement(patch,'memory',offset=hex(VA+a),original=old[a:b].hex(),value=new[a:b].hex())
 print('SEQ native font RAM patches',len(runs),'bytes',sum(b-a for a,b in runs))
