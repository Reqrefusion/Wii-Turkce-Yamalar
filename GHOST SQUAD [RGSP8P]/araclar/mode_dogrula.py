"""Independently verify native GVX atlas/index, targeted sprite bytes and exact preserved regions."""
import csv,hashlib,struct
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def verify_mode(root,source,manifest):
 path='spr/MODE.gvx';original=(source/'files'/path).read_bytes();out=(root/'yama/riivolution/RGSP8P/files'/path).read_bytes()
 m=manifest['mode'];table=root/'ceviri/mode_labels.csv'
 assert len(original)==len(out)==m['size'] and sha(original)==m['source_sha256'] and sha(out)==m['patched_sha256'] and sha(table.read_bytes())==m['csv_sha256']
 read=lambda b,o,k=4:int.from_bytes(b[o:o+k],'big')
 texcount,index,sprites,spritebase=(read(original,o) for o in (0,4,8,12));data=index+4*texcount
 allowed=set();n=0;seen=set()
 for row,record in zip(csv.DictReader(table.open(encoding='utf-8')),m['records'],strict=True):
  i,t,x,y,X,Y=map(lambda k:int(row[k]),('sprite','texture','x','y','X','Y'));assert i==record['sprite'] and row['TR']==record['TR'] and i not in seen;seen.add(i)
  sp=spritebase+i*32;assert read(original,sp)==t and tuple(read(original,sp+k,2) for k in (24,26,28,30))==(x,y,X,Y)
  for j in range(sprites):
   if i==j:continue
   s=spritebase+j*32
   if read(original,s)!=t:continue
   u,v,U,V=(read(original,s+k,2) for k in (24,26,28,30));assert max(x,u)>=min(X,U) or max(y,v)>=min(Y,V)
  start=data+read(original,index+4*t);assert original[start:start+4]==b'GCIX' and original[start+16:start+20]==b'GVRT' and original[start+27]==5
  w,h=read(original,start+28,2),read(original,start+30,2);assert 0<=x<X<=w and 0<=y<Y<=h
  before=bytearray();after=bytearray();opaque=0
  for yy in range(y,Y):
   for xx in range(x,X):
    block=(yy//4)*(w//4)+xx//4;off=start+32+block*32+8*(yy%4)+2*(xx%4)
    assert off not in allowed;allowed.add(off);allowed.add(off+1);before.extend(original[off:off+2]);after.extend(out[off:off+2]);v=read(out,off,2);opaque+=bool(v&0x8000 or v&0x7000)
  assert before!=after and sha(before)==record['before_sha256'] and sha(after)==record['after_sha256'] and opaque>15
  n+=1
 assert n==60 and all(a==b or i in allowed for i,(a,b) in enumerate(zip(original,out)))
 print('MODE HATA 0:',n,'localized RGB5A3 sprite rectangles; all other bytes, sprite geometry, textures and index unchanged')
