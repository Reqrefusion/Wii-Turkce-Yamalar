"""Native CI8 legal screens. Source and every non-text pixel are guarded."""
import csv,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SKUP78/extra/files/loc/eng/levels/legal.res'
PATH='loc/eng/levels/legal.res'
SHA='8cf5b90bfd91f6d9c73ba33379e12ee97ac76ca16ea64cfaf9bf95a1ed21d805'
def decode(q):
 assert len(q)==262336 and struct.unpack_from('>HH',q,16)==(512,512)
 assert struct.unpack_from('>64H',q,64)[0]==0 and struct.unpack_from('>64H',q,64)[-1]==65535
 a=np.frombuffer(q[192:],dtype=np.uint8).reshape(128,64,4,8).transpose(0,2,1,3).reshape(512,512)[::-1].copy()
 assert a.max()==63
 return a
def encode(q,a):
 return q[:192]+a[::-1].reshape(128,4,64,8).transpose(0,2,1,3).tobytes()
def spec_rows():
 return list(csv.DictReader((ROOT/'ceviri/legal.csv').open(encoding='utf8',newline='')))
def render(q,s):
 a=decode(q);x,y,X,Y=map(int,(s['x0'],s['y0'],s['x1'],s['y1']))
 W,H=X-x,Y-y
 from native_varliklar import region
 mask,rec=region('legal',q,s);assert mask.shape==(H,W)
 before=a.copy();a[y:Y,x:X]=mask
 assert np.any(a!=before)
 return encode(q,a)
def build_legal(source=SOURCE):
 b=source.read_bytes();assert hashlib.sha256(b).hexdigest()==SHA
 base,_,di=struct.unpack_from('>III',b,12);assert struct.unpack_from('>I',b,di)[0]==4
 out=bytearray(b)
 for row in spec_rows():
  i=int(row['member']);typ,o,l,al,rel,c=struct.unpack_from('>4s5I',b,di+8+24*i);assert typ==b'surf'
  q=b[base+o:base+o+l];assert hashlib.sha256(q).hexdigest()==row['sha256']
  out[base+o:base+o+l]=render(q,row)
 assert len(out)==len(b)
 return {PATH:bytes(out)}
