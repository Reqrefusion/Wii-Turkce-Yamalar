from pathlib import Path
import re,struct
from collections import defaultdict,deque
import struct
def unpack(b):
 if b[:4]!=b'ALLZ':return b
 l,d,r=b[5:8];size=int.from_bytes(b[8:12],'little');p=12;bits=n=0;o=bytearray()
 def take(k):
  nonlocal bits,n,p
  while n<k:
   bits|=b[p]<<n;p+=1;n+=8
  val=bits&((1<<k)-1);bits>>=k;n-=k;return val
 def code(k):
  a=k
  while take(1):a+=1
  return (1<<a)-(1<<k)+take(a)
 def raw():
  nonlocal p
  z=1+code(r);o.extend(b[p:p+z]);p+=z
 assert take(1)==0
 raw()
 while len(o)<size:
  dist=1+code(d);length=3+code(l)
  if dist>len(o) or len(o)+length>size:raise ValueError((p,len(o),dist,length,o[:25]))
  tmp=o[-dist:][:length];o.extend((tmp*((length+dist-1)//dist))[:length])
  if len(o)<size and not take(1):raw()
 assert len(o)==size and p==len(b),(p,len(b),len(o))
 return bytes(o)

def pack(b,params):
 l,d,r=params
 out=bytearray(b'ALLZ\x00'+params+struct.pack('<I',len(b)))
 bit=0;pos=0
 def put(a,k):
  nonlocal bit,pos
  while k:
   if not bit:pos=len(out);out.append(0)
   n=min(k,8-bit);out[pos]|=(a&((1<<n)-1))<<bit;bit=(bit+n)%8;k-=n;a>>=n
 def code(a,k):
  v=a+(1<<k);n=v.bit_length()-1
  put((1<<(n-k))-1,n-k+1);put(v,n)
 last=defaultdict(lambda:deque(maxlen=12))
 i=start=0
 while i<len(b):
  key=b[i:i+3];hits=last[key];best=2
  if i+2<len(b):
   for j in reversed(hits):
    if b[j+best:j+best+1]!=b[i+best:i+best+1]:continue
    n=3
    while i+n<len(b) and b[j+n]==b[i+n]:n+=1
    if n>best and (n>=4 or i-j<2048):best=n;dist=i-j
    if best>=256:break
  if best<3:hits.append(i);i+=1;continue
  if start<i:
   put(0,1);code(i-start-1,r);out.extend(b[start:i])
  else:put(1,1)
  code(dist-1,d);code(best-3,l)
  for j in range(i,i+best):last[b[j:j+3]].append(j)
  i+=best;start=i
 if start<len(b):
  put(0,1);code(len(b)-start-1,r);out.extend(b[start:])
 assert unpack(out)==b
 return bytes(out)
def members(b):
 assert b[:5]==b'ALAR\x03'
 for j in range(int.from_bytes(b[6:8],'big')):
  h=struct.unpack_from('>H',b,18+2*j)[0]
  x,z=struct.unpack_from('>II',b,h+4)
  yield b[h+18:b.index(0,h+18)].decode(),x,z,h
def inner(b,j):
 assert b[:5]==b'ALAR\x02'
 x,z=struct.unpack_from('>II',b,20+j*16)
 return b[x:x+z]
def replace_entry(b,j,new):
 h=20+j*16;x,z=struct.unpack_from('>II',b,h)
 if len(new)<=z:
  out=bytearray(b);out[x:x+len(new)]=new
 else:
  extra=(len(new)-z+31)//32*32
  out=bytearray(b[:x]+new+bytes(z+extra-len(new))+b[x+z:])
  for k in range(int.from_bytes(b[6:8],'big')):
   a=20+k*16;p=struct.unpack_from('>I',b,a)[0]
   if p>x:struct.pack_into('>I',out,a,p+extra)
 struct.pack_into('>I',out,h+4,len(new))
 for k in range(int.from_bytes(b[6:8],'big')):
  assert inner(out,k)==(new if k==j else inner(b,k))
 return bytes(out)

