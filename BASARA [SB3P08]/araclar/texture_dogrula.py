"""Independent native TEX0 pixel-address verification. All source bytes outside selected masks exact."""
import struct,hashlib
import numpy as np

def sha(b):return hashlib.sha256(b).hexdigest()
def geom(b):
 t=b.index(b'TEX0');size=int.from_bytes(b[t+4:t+8],'big');o=t+int.from_bytes(b[t+16:t+20],'big');w,h,f,mip=struct.unpack_from('>HHII',b,t+28);assert mip==1;return o,w,h,f,t+size-o

def verify_texture(a,b,rows):
 o,w,h,f,n=geom(a);assert geom(a)==geom(b) and len(a)==len(b) and a[:o]==b[:o] and a[o+n:]==b[o+n:]
 mask=np.zeros((h,w),bool);changed=np.zeros((h,w),bool)
 for row in rows:
  assert row['source_sha256']==sha(a);x,y,X,Y=map(int,row['rect'].split(';'));assert 0<=x<X<=w and 0<=y<Y<=h and not mask[y:Y,x:X].any();mask[y:Y,x:X]=True
 for y in range(h):
  for x in range(w):
   if f in (3,5):
    k=o+((y//4)*(w//4)+x//4)*32+((y%4)*4+x%4)*2;v=a[k:k+2];V=b[k:k+2]
   elif f==6:
    k=o+((y//4)*(w//4)+x//4)*64+((y%4)*4+x%4)*2;v=a[k:k+2]+a[k+32:k+34];V=b[k:k+2]+b[k+32:k+34]
   elif f==8:
    k=o+((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2;shift=0 if x%2 else 4;v=(a[k]>>shift)&15;V=(b[k]>>shift)&15
   elif f==9:
    k=o+((y//4)*(w//8)+x//8)*32+(y%4)*8+(x%8);v=a[k];V=b[k]
   else:raise ValueError(f)
   if v!=V:assert mask[y,x];changed[y,x]=True
 for row in rows:
  x,y,X,Y=map(int,row['rect'].split(';'));assert changed[y:Y,x:X].any()
 return int(changed.sum())
