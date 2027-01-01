"""Native multi-group MMSEA pack inventory, excluding non-graphics media."""
import struct as s
from itertools import accumulate
def textures(d):
 gs=d[:8]==b'pack\0\x07\x02\x01'
 if gs:
  counts=tuple(d[8:15]);assert counts==(1,1,1,1,7,7,5)
  group_starts=s.unpack_from('>7H',d,0x18);assert len(d)==0x54b8e0
  table=s.unpack_from('>24I',d,0x34);assert table[0]==0xa0 and table[-1]==len(d)
  graphics=((0,8),(1,3),(2,9),(3,15),(19,1))
 else:
  assert d[:7]==b'pack\0\x0a\x02'
  counts=tuple(d[8:18]);assert counts==(1,1,1,1,7,7,1,3,2,5)
  group_starts=s.unpack_from('>10H',d,0x1c);assert len(d)==0x581f00
  table=s.unpack_from('>30I',d,0x44);assert table[0]==0xc0 and table[-1]==len(d)
  graphics=((0,8),(1,3),(2,7),(3,13),(20,1),(23,17),(25,1))
 assert group_starts==tuple(accumulate((0,)+counts[:-1]))
 assert all(a<b and a%32==0 for a,b in zip(table,table[1:]))
 tex=[];nobj=0
 for section,(a,b) in enumerate(zip(table,table[1:])):
  if d[a:a+4]==b'NGIF':
   p=a;tags=[]
   while p<b:
    tag=d[p:p+4];n=s.unpack_from('<I',d,p+4)[0]
    assert tag in (b'NGIF',b'NGMO',b'NGTL',b'NGOB',b'NGMM',b'NGMT',b'NOF0',b'NFN0',b'NEND') and p+8+n<=b
    tags.append(tag);p+=8+n
   assert p==b and tags[0]==b'NGIF' and tags[-3:]==[b'NOF0',b'NFN0',b'NEND'];nobj+=1;continue
  n,fmt=s.unpack_from('>HH',d,a);assert (section,n) in graphics
  assert fmt in (0,1)
  rel=s.unpack_from('>'+str(n)+'I',d,a+4)
  names=d[a+4+4*n+n*fmt:a+rel[0]].split(b'\0')
  assert len(names)>=n and all(x for x in names[:n])
  starts=[a+i for i in rel]+[b];assert all(x<y for x,y in zip(starts,starts[1:]))
  for j,(x,y) in enumerate(zip(starts,starts[1:])):
   assert d[x:x+4]==b'GCIX' and s.unpack_from('<I',d,x+4)[0]==8
   p=x+16;assert d[p:p+4]==b'GVRT';end=p+8+s.unpack_from('<I',d,p+4)[0]
   assert end<=y and y-end<32 and not any(d[end:y])
   tex.append((p,end,section,j,names[j]))
 if gs:assert len(tex)==36 and nobj==18
 else:
  assert len(tex)==50 and nobj==22
  assert tex[27]==(0x441a90,0x481ca0,3,9,b'filename_153')
 return tex
