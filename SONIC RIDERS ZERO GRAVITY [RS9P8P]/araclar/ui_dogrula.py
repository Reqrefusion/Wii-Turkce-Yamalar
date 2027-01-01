"""Independent CI8 native byte-region validation."""
import csv,hashlib,struct
from pathlib import Path
def rows(root):
 with (root/'ceviri/ui_labels.csv').open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def mmsea_member(a,index):
 # Independent structure walk using section counts/cumulative start indices,
 # GCIX member pointers and the full NGIF chunk grammar, never a magic scan.
 gs=a[:8]==b'pack\0\x07\x02\x01'
 if gs:
  assert len(a)==0x54b8e0
  counts=list(a[8:15]);sections=sum(counts);assert sections==23
  starts=[int.from_bytes(a[24+i*2:26+i*2],'big') for i in range(7)]
  offsets=[int.from_bytes(a[52+4*i:56+4*i],'big') for i in range(sections+1)]
  graphics=[(0,8),(1,3),(2,9),(3,15),(19,1)];assert offsets[0]==160
 else:
  assert a[:8]==b'pack\0\x0a\x02\x01' and len(a)==0x581f00
  counts=list(a[8:18]);sections=sum(counts);assert sections==29
  starts=[int.from_bytes(a[28+i*2:30+i*2],'big') for i in range(10)]
  offsets=[int.from_bytes(a[68+4*i:72+4*i],'big') for i in range(sections+1)]
  graphics=[(0,8),(1,3),(2,7),(3,13),(20,1),(23,17),(25,1)];assert offsets[0]==192
 assert starts==[sum(counts[:i]) for i in range(len(counts))]
 assert offsets[-1]==len(a) and all(x<y and not x%32 for x,y in zip(offsets,offsets[1:]))
 members=[];objects=0
 for sec,(lo,hi) in enumerate(zip(offsets,offsets[1:])):
  if a[lo:lo+4]==b'NGIF':
   q=lo;tags=[]
   while q<hi:
    tag=a[q:q+4];size=int.from_bytes(a[q+4:q+8],'little')
    assert tag in [b'NGIF',b'NGMO',b'NGTL',b'NGOB',b'NGMM',b'NGMT',b'NOF0',b'NFN0',b'NEND'];tags.append(tag);q+=8+size
   assert q==hi and tags[0]==b'NGIF' and tags[-1]==b'NEND';objects+=1
  else:
   n=int.from_bytes(a[lo:lo+2],'big');assert (sec,n) in graphics
   table=[lo+int.from_bytes(a[lo+4+i*4:lo+8+i*4],'big') for i in range(n)]+[hi]
   for i,(p,e) in enumerate(zip(table,table[1:])):
    assert a[p:p+8]==b'GCIX\x08\0\0\0' and a[p+16:p+20]==b'GVRT'
    end=p+24+int.from_bytes(a[p+20:p+24],'little')
    assert end<=e and e-end<32 and not any(a[end:e])
    members.append((p+16,end,sec,i))
 if gs:assert len(members)==36 and objects==18
 else:assert len(members)==50 and objects==22 and members[27]==(0x441a90,0x481ca0,3,9)
 return members[index][:2]
def check(a,b,rr):
 assert len(a)==len(b) and a[:4]==b'pack';allowed=set();changed=0
 for r in rr:
  idx=int(r['TEX'])
  if r['PACK'] in ('/MMSEA.P;1','/MMSEA_GS.P;1'):
   pos,end=mmsea_member(a,idx);assert mmsea_member(b,idx)==(pos,end)
  else:
   pos=0
   for i in range(idx+1):
    pos=a.find(b'GVRT',pos);assert pos>=0;pos+=4
   pos-=4;end=pos+8+int.from_bytes(a[pos+4:pos+8],'little')
  assert hashlib.sha256(a[pos:end]).hexdigest()==r['SHA256']
  if r['PACK']=='/NRNK_E.P;1' and (idx,int(r['Y0'])) in ((3,138),(5,68)):
   w0=int.from_bytes(a[pos+12:pos+14],'big');seam=160 if idx==3 else 89
   if idx==3:
    def src_alpha(x,y):return a[pos+16+64*((y>>2)*(w0>>2)+(x>>2))+2*((y&3)*4+(x&3))]
    span=range(0,127)
   else:
    palette=[int.from_bytes(a[pos+16+2*i:pos+18+2*i],'big') for i in range(256)]
    def src_alpha(x,y):
     v=palette[a[pos+528+32*((y>>2)*(w0>>3)+(x>>3))+(y&3)*8+(x&7)]]
     return 7 if v&32768 else (v>>12)&7
    span=range(w0)
   above={x for x in span if src_alpha(x,seam-1)};below={x for x in span if src_alpha(x,seam)}
   assert not any(abs(x-y)<=1 for x in above for y in below)
  if r['STYLE'].startswith('w_'):
   assert a[pos+10:pos+12]==b'\0\x05' and a[pos:pos+16]==b[pos:pos+16]
   w,h=struct.unpack_from('>HH',a,pos+12);assert end==pos+16+w*h*2
   x0,y0,x1,y1=map(lambda k:int(r[k]),['X0','Y0','X1','Y1']);assert 0<=x0<x1<=w and 0<=y0<y1<=h
   pts=[];out=[];n=0;oldset=set();newset=set()
   def opaque(v):return bool(v&0x8000 or v&0x7000)
   for y in range(y0,y1):
    for x in range(x0,x1):
     i=pos+16+32*((y>>2)*(w>>2)+(x>>2))+2*((y&3)*4+(x&3))
     assert not allowed.intersection((i,i+1));allowed.update((i,i+1))
     u=int.from_bytes(a[i:i+2],'big');v=int.from_bytes(b[i:i+2],'big');oldset.add(u);newset.add(v)
     if opaque(u):pts.append((x,y))
     if opaque(v):out.append((x,y))
     n+=u!=v
   assert newset<=oldset and pts and out and n>0
   assert (min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts)+1,max(y for x,y in pts)+1)==(x0,y0,x1,y1)
   changed+=n;continue
  if r['STYLE'].startswith('r_'):
   assert a[pos+10:pos+12]==b'\0\x06' and a[pos:pos+16]==b[pos:pos+16]
   w,h=struct.unpack_from('>HH',a,pos+12);assert end==pos+16+w*h*4
   x0,y0,x1,y1=map(lambda k:int(r[k]),['X0','Y0','X1','Y1'])
   assert 0<=x0<x1<=w and 0<=y0<y1<=h
   pts=[];out=[];n=0
   for y in range(y0,y1):
    for x in range(x0,x1):
     i=pos+16+64*((y>>2)*(w>>2)+(x>>2))+2*((y&3)*4+(x&3));indices=(i,i+1,i+32,i+33)
     assert not allowed.intersection(indices);allowed.update(indices)
     if a[i]:pts.append((x,y))
     if b[i]:out.append((x,y))
     n+=any(a[z]!=b[z] for z in indices)
   assert pts and out and n>0
   assert (min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts)+1,max(y for x,y in pts)+1)==(x0,y0,x1,y1)
   changed+=n;continue
  assert a[pos+10:pos+12]==b'\x28\x09' and a[pos:pos+528]==b[pos:pos+528]
  w=int.from_bytes(a[pos+12:pos+14],'big');h=int.from_bytes(a[pos+14:pos+16],'big')
  assert end==pos+528+w*h
  pal=[int.from_bytes(a[pos+16+2*i:pos+18+2*i],'big') for i in range(256)]
  alpha=[7 if v&32768 else (v>>12)&7 for v in pal]
  x0,y0,x1,y1=map(lambda k:int(r[k]),['X0','Y0','X1','Y1']);assert 0<=x0<x1<=w and 0<=y0<y1<=h
  pts=[];out=[];n=0;palette=set(a[pos+528:end]);roi=[]
  for y in range(y0,y1):
   for x in range(x0,x1):
    i=pos+528+((y>>2)*(w>>3)+(x>>3))*32+(y&3)*8+(x&7)
    assert i not in allowed;allowed.add(i)
    if alpha[a[i]]:pts.append((x,y))
    if alpha[b[i]]:out.append((x,y))
    assert b[i] in palette;n+=a[i]!=b[i];roi.append(i)
  if r['STYLE'].startswith(('m_','menu_')):
   original_indices={a[i] for i in roi};assert all(b[i] in original_indices or not alpha[b[i]] for i in roi)
  assert pts and out and n>0
  assert (min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts)+1,max(y for x,y in pts)+1)==(x0,y0,x1,y1)
  changed+=n
 assert all(i in allowed for i,(u,v) in enumerate(zip(a,b)) if u!=v)
 from native_work import ui_apply
 assert ui_apply(a,rr)==(b,changed)
 return len(rr),changed
