"""JDLZ roundtrip based on the game's native decoder (little-endian header)."""
import struct
def unpack(b):
 assert b[:8]==b'JDLZ\x02\x10\0\0'
 size,total=struct.unpack_from('<2I',b,8);assert total==len(b)
 out=bytearray();i=18;f1=b[16]|256;f2=b[17]|256
 while len(out)<size:
  ref=f1&1
  if ref:
   a,c=b[i:i+2];i+=2
   if f2&1:n=(a>>4)*256+c+3;dist=(a&15)+1
   else:n=(a&31)+3;dist=(a>>5)*256+c+17
   assert 0<dist<=len(out) and len(out)+n<=size
   for _ in range(n):out.append(out[-dist])
  else:out.append(b[i]);i+=1
  f1>>=1
  if f1==1:
   if len(out)==size:break
   f1=b[i]|256;i+=1
  if ref:
   f2>>=1
   if f2==1:
    if len(out)==size:break
    f2=b[i]|256;i+=1
 assert len(out)==size
 return bytes(out)
def pack(data):
 out=bytearray(b'JDLZ\x02\x10\0\0'+bytes(8)+bytes(2))
 f1p=16;f2p=17;f1bit=f2bit=0
 last={};i=0;n=len(data)
 while i<n:
  best=0;dist=0
  if i+3<=n:
   key=data[i:i+3];pos=last.get(key,-99999)
   d=i-pos
   if 1<=d<=2064:
    lim=min(n-i,4098 if d<=16 else 34);k=3
    while k<lim and data[i+k]==data[i+k-d]:k+=1
    best=k;dist=d
  if best>=3:
   out[f1p]|=1<<f1bit
   if dist<=16:
    out[f2p]|=1<<f2bit
    length=best-3;out.extend(bytes(((length>>8)<<4|(dist-1),length&255)))
   else:
    d=dist-17;out.extend(bytes(((d>>8)<<5|(best-3),d&255)))
   take=best;f2bit+=1
  else:
   out.append(data[i]);take=1
  for j in range(i,min(i+take,n-2)):last[data[j:j+3]]=j
  i+=take;f1bit+=1
  if f1bit==8:f1p=len(out);out.append(0);f1bit=0
  if f2bit==8:f2p=len(out);out.append(0);f2bit=0
 struct.pack_into('<2I',out,8,n,len(out))
 assert unpack(out)==data
 return bytes(out)
