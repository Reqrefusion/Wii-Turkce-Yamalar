"""Nintendo LZH8: format independently implemented from hcs public-domain format description.
Reference: https://github.com/hcs64/vgm_ripping/tree/master/decompression/lzh8_cmpdec
"""
import struct
class Bits:
 def __init__(self,d,p=0): self.d=d; self.i=p; self.n=0; self.v=0
 def get(self,n):
  while self.n<n:
   self.v=(self.v<<8)|self.d[self.i]; self.i+=1; self.n+=8
  self.n-=n
  r=self.v>>self.n
  self.v &= (1<<self.n)-1
  return r
def tree(d,p,w):
 nlen=2 if w==9 else 1
 size=(int.from_bytes(d[p:p+nlen],'little')+1)*4
 b=Bits(d,p+nlen); arr=[0]
 for _ in range(min((size-nlen)*8//w, (1<<(w+1))-1)): arr.append(b.get(w))
 return arr,p+size
def symbol(b,arr,w):
 i=1
 while True:
  c=b.get(1); v=arr[i]
  j=(i&~1)+2*((v&((1<<(w-2))-1))+1)+c
  if v & (1<<(w-1-c)): return arr[j]
  i=j
def decode(d):
 assert d[0]==0x40
 n=int.from_bytes(d[1:4],'little');p=4
 if n==0:n=int.from_bytes(d[4:8],'little');p=8
 a,p=tree(d,p,9);z,p=tree(d,p,5);b=Bits(d,p);out=bytearray()
 while len(out)<n:
  v=symbol(b,a,9)
  if v<256:out.append(v)
  else:
   ln=min(n-len(out),v-256+3); dp=symbol(b,z,5)
   dist=1 if dp==0 else (1<<(dp-1))+b.get(dp-1)+1
   assert 0<dist<=len(out)
   s=out[-dist:]
   out.extend((s*((ln+len(s)-1)//len(s)))[:ln])
 return bytes(out)

def u8(d):
 assert d[:4]==b'\x55\xaa\x38\x2d'
 rt,hs,base=struct.unpack_from('>3I',d,4)
 n=struct.unpack_from('>I',d,rt+8)[0];names=rt+12*n
 st=[(n,'')];out={}
 for i in range(1,n):
  while i>=st[-1][0]:st.pop()
  a,o,l=struct.unpack_from('>3I',d,rt+12*i)
  q=names+(a&0xffffff); name=d[q:d.index(b'\0',q)].decode('ascii')
  name=st[-1][1]+'/'+name
  if a>>24:st.append((l,name))
  else:out[name]=(o,l)
 return out
def recursive(d,base=''):
 for name,(o,l) in u8(d).items():
  raw=d[o:o+l]
  if raw[:4]==b'\x55\xaa\x38\x2d':yield from recursive(raw,base+name+'::')
  else:yield base+name,raw

# Use original full literal/length and distance codebooks; only token stream changes.
def codes(a,w,i=1,v=0,k=0):
 q=a[i]
 for c in range(2):
  j=(i&~1)+2*((q&((1<<(w-2))-1))+1)+c
  if q & (1<<(w-1-c)): yield a[j],(v*2+c,k+1)
  else:yield from codes(a,w,j,v*2+c,k+1)
class Writer:
 def __init__(self,out):self.out=out;self.v=0;self.n=0
 def put(self,v,k):
  self.v=(self.v<<k)|v;self.n+=k
  while self.n>=8:
   self.n-=8;self.out.append(self.v>>self.n);self.v&=(1<<self.n)-1
 def finish(self):
  if self.n:self.out.append(self.v<<(8-self.n))
  self.out.extend(b'\0'*(-len(self.out)%4))
  return bytes(self.out)
def encode(raw,template):
 assert template[0]==0x40 and int.from_bytes(template[1:4],'little')>0 and len(raw)<1<<24
 a,p=tree(template,4,9);z,p=tree(template,p,5)
 codes_a=dict(codes(a,9));codes_z=dict(codes(z,5))
 assert set(codes_a)==set(range(512))
 w=Writer(bytearray(b'\x40'+len(raw).to_bytes(3,'little')+template[4:p]))
 last={};n=len(raw);i=0
 while i<n:
  ln=0;dist=0;m=0
  if i+2<n:
   key=raw[i:i+3]; prev=last.get(key,(-1,-1))
   for pos in prev:
    if pos<0:continue
    d=i-pos;v=d-1;dc=v.bit_length()
    if dc not in codes_z:continue
    lo=3;hi=min(n-i,258)
    # source match can overlap; equal source byte strings ensure validity.
    while lo<hi:
     mid=(lo+hi+1)//2
     if raw[pos:pos+mid]==raw[i:i+mid]:lo=mid
     else:hi=mid-1
    if lo>ln: ln=lo;dist=d;m=dc
    if ln==min(n-i,258):break
  if ln>=3:
   v=dist-1;nbit=max(m-1,0)
   cost=codes_a[ln+253][1]+codes_z[m][1]+nbit
   if cost>=sum(codes_a[x][1] for x in raw[i:i+ln]):ln=0
  if ln>=3:
   w.put(*codes_a[ln+253]);w.put(*codes_z[m])
   if m>1:w.put(v&((1<<(m-1))-1),m-1)
   step=ln
  else:
   w.put(*codes_a[raw[i]]);step=1
  for j in range(i,min(i+step,n-2)):
   key=raw[j:j+3];prev=last.get(key,(-1,-1));last[key]=(j,prev[0])
  i+=step
 return w.finish()
def rebuild_u8(d,changes):
 old=u8(d);assert not set(changes)-set(old)
 rt,hs,base=struct.unpack_from('>3I',d,4);n=struct.unpack_from('>I',d,rt+8)[0]
 files=[rt+12*i for i in range(1,n) if d[rt+12*i]==0]
 assert len(files)==len(old)
 out=bytearray(d[:base])
 for (name,(o,l)),at in zip(old.items(),files):
  assert struct.unpack_from('>II',d,at+4)==(o,l)
  v=changes.get(name,d[o:o+l])
  out.extend(b'\0'*(-len(out)%32))
  struct.pack_into('>II',out,at+4,len(out),len(v));out.extend(v)
 out.extend(b'\0'*(-len(out)%32))
 after=u8(out)
 assert set(after)==set(old)
 for name,(o,l) in old.items():
  a,n=after[name];assert out[a:a+n]==changes.get(name,d[o:o+l])
 return bytes(out)
