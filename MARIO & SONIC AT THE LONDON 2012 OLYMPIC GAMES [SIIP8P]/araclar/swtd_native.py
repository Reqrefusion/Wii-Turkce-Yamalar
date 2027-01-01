"""Guarded SEGA SurfRide SWTD native texture reader (CI8/CMPR)."""
import struct as s,hashlib
from PIL import Image
from pathlib import Path
import numpy as np
def sha(b):return hashlib.sha256(b).hexdigest()
def textures(b):
 assert b[:4]==b'SWIF' and b[32:36]==b'SWTD'
 assert s.unpack_from('>I',b,16)[0]+32==len(b)
 base=64;version,n,table=s.unpack_from('>III',b,base)
 assert version==0x20af30 and table==12 and n>0
 rr=[]
 for i in range(n):
  t,p=s.unpack_from('>II',b,base+table+i*8)
  desc=base+t;h,w,fmt,offset=s.unpack_from('>HHII',b,desc);at=base+offset
  assert w>0 and h>0 and desc+36<=at<=len(b)
  if fmt==9:
   pa=base+p;count=s.unpack_from('>H',b,pa)[0];v=s.unpack_from('>I',b,pa+8)[0];mode=b[pa+7];palpos=base+v
   assert count==256 and mode==2 and palpos+count*2<=desc
   size=((w+7)//8)*((h+3)//4)*32
  elif fmt==14:
   assert p==0;palpos=None;size=((w+7)//8)*((h+7)//8)*32
  elif fmt in (0,1,2,3):
   assert p==0;palpos=None
   tw,th=(8,8) if fmt==0 else (8,4) if fmt in (1,2) else (4,4)
   size=((w+tw-1)//tw)*((h+th-1)//th)*32
  else:raise ValueError((i,h,w,fmt,p))
  assert at+size<=len(b)
  rr.append((i,w,h,fmt,at,size,palpos))
 return rr
def rgb5a3(v):
 if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
 return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def pal(b,at):
 return np.asarray([rgb5a3(x) for x in s.unpack_from('>256H',b,at)],dtype=np.uint8)
def ci8(b,r):
 _,w,h,fmt,at,size,p=r;assert fmt==9
 return np.frombuffer(b[at:at+size],dtype='uint8').reshape((h+3)//4,(w+7)//8,4,8).transpose(0,2,1,3).reshape(((h+3)//4)*4,((w+7)//8)*8).copy()
def ci8_encode(v):
 h,w=v.shape;assert h%4==w%8==0
 return v.reshape(h//4,4,w//8,8).transpose(0,2,1,3).tobytes()
def rgb565(v):return np.asarray(((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31,255),dtype=np.int32)
def cmpr(b,r):
 _,w,h,fmt,at,size,_=r;assert fmt==14
 out=np.zeros((((h+7)//8)*8,((w+7)//8)*8,4),dtype='uint8');k=at
 for y in range(0,out.shape[0],8):
  for x in range(0,out.shape[1],8):
   for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
    c0,c1=s.unpack_from('>HH',b,k);a,b1=rgb565(c0),rgb565(c1)
    c=(a,b1,(2*a+b1)//3,(a+2*b1)//3) if c0>c1 else (a,b1,(a+b1)//2,np.asarray((0,0,0,0)))
    for yy in range(4):
     v=b[k+4+yy]
     for xx in range(4):out[y+dy+yy,x+dx+xx]=c[(v>>(6-2*xx))&3]
    k+=8
 assert k==at+size
 return out
def intensity(b,r):
 _,w,h,fmt,at,size,_=r;raw=np.frombuffer(b[at:at+size],dtype='uint8')
 if fmt==0:
  v=np.stack((raw>>4,raw&15),axis=-1).reshape(-1)*17;tw,th=8,8
 elif fmt in (1,2):v=raw;tw,th=8,4
 else:v=raw.reshape(-1,2);tw,th=4,4
 H,W=((h+th-1)//th)*th,((w+tw-1)//tw)*tw
 if fmt==3:
  v=v.reshape(H//th,W//tw,th,tw,2).transpose(0,2,1,3,4).reshape(H,W,2);a,i=v[:,:,0],v[:,:,1]
 else:
  v=v.reshape(H//th,W//tw,th,tw).transpose(0,2,1,3).reshape(H,W)
  if fmt==2:a=(v>>4)*17;i=(v&15)*17
  else:a=np.full(v.shape,255,dtype='uint8');i=v
 return np.stack((i,i,i,a),axis=-1)
def preview(b,r):
 _,w,h,fmt,_,_,p=r
 a=pal(b,p)[ci8(b,r)] if fmt==9 else cmpr(b,r) if fmt==14 else intensity(b,r)
 return Image.fromarray(a[:h,:w],'RGBA')
