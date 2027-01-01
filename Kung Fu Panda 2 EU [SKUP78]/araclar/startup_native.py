'''English Wii safety surfaces, native CI8 and palettes preserved.'''
from pathlib import Path
import struct,hashlib,csv,collections,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SKUP78/startup-ui-source/files/wiistartup.res'
PATH='wiistartup.res'
SHA='78e514002b677995de53db0e52c43c6ad53760c93750f8be97c45722f1bf3088'
MEMBERS={5,12,19,26,33,40}
def sha(b):return hashlib.sha256(b).hexdigest()
def rows():
 with (ROOT/'ceviri/startup.csv').open(encoding='utf-8-sig',newline='') as f:r=list(csv.DictReader(f))
 assert len(r)==12 and {(int(x['member']),x['region']) for x in r}=={(i,k) for i in MEMBERS for k in ('body','footer')}
 return r
def layout(q):
 assert q[12:16]==bytes.fromhex('04010103');w,h=struct.unpack_from('>HH',q,16);assert w in (640,853) and h==480;pad=(w+7)//8*8;pc=struct.unpack_from('>H',q,40)[0];start=len(q)-pad*h
 assert 1<=pc<=256 and start==(64+2*pc+31)//32*32
 pal=np.array(struct.unpack_from('>'+str(pc)+'H',q,64),dtype=np.int32)
 rgb=np.stack(((pal>>11)*255//31,((pal>>5)&63)*255//63,(pal&31)*255//31),axis=1)
 a=np.frombuffer(q[start:],dtype=np.uint8).reshape(h//4,pad//8,4,8).transpose(0,2,1,3).reshape(h,pad)[::-1].copy()
 assert a.max()<pc
 return w,h,pad,start,rgb,a
def render(q,rr):
 w,h,pad,start,pal,a=layout(q);assert len(rr)==2;white=np.where(np.all(pal==255,axis=1))[0];assert len(white)==1
 before=a.copy();rects=[]
 for r in rr:
  x,y,X,Y=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));assert 0<=x<X<=w and 0<=y<Y<=h;W,H=X-x,Y-y
  assert all(X<=u or x>=U or Y<=v or y>=V for u,v,U,V in rects);rects.append((x,y,X,Y))
  from native_varliklar import region
  mask,rec=region('startup',q,r);assert mask.shape==(H,W)
  a[y:Y,x:X]=mask
  assert np.any(a[y:Y,x:X]!=before[y:Y,x:X])
 assert np.array_equal(a[:,w:],before[:,w:])
 out=q[:start]+a[::-1].reshape(h//4,4,pad//8,8).transpose(0,2,1,3).tobytes()
 assert len(out)==len(q);return out
def build(source=SOURCE):
 b=source.read_bytes();assert sha(b)==SHA;base,_,di=struct.unpack_from('>III',b,12);assert struct.unpack_from('>I',b,di)[0]==46
 grouped=collections.defaultdict(list)
 for r in rows():grouped[int(r['member'])].append(r)
 out=bytearray(b)
 for i,rs in grouped.items():
  t,o,l,*_=struct.unpack_from('>4s5I',b,di+8+24*i);assert t==b'surf';q=b[base+o:base+o+l];j=base+o+4+struct.unpack_from('>i',q,4)[0];name=b[j:b.index(b'\0',j)].decode('ascii')
  assert all(r['name']==name and r['source_sha256']==sha(q) and r['TR'] and r['TR']!=r['EN'] for r in rs)
  assert 'english' in name;out[base+o:base+o+l]=render(q,rs)
 assert len(out)==len(b);return {PATH:bytes(out)}
