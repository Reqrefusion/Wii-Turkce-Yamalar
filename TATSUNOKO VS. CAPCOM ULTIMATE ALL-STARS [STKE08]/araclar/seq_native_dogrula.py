"""Independent STKE08 2CBE debug-font validation; uses direct tile offset math.
Source code/geometry/dispatch are source-SHA guarded; no runtime claim.
"""
import hashlib,struct
from pathlib import Path
SRC_SHA='22037ab6adf56610e97715206821521487d0992350751a5eebba1473c417ed5c'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/STKE08/kaynak/sys/main.dol'
def verify(nodes):
 d=SOURCE.read_bytes();assert hashlib.sha256(d).hexdigest()==SRC_SHA
 # Independently parse DOL memory layout and map runtime addresses.
 sections=[tuple(struct.unpack_from('>I',d,k+4*i)[0] for k in (0,0x48,0x90)) for i in range(18)]
 def fileoff(addr,size=1):
  hits=[o+addr-a for o,a,n in sections if n and a<=addr and addr+size<=a+n]
  assert len(hits)==1
  return hits[0]
 T=fileoff(0x80356910,99*8);A=fileoff(0x80356c20,256*80);END=A+256*80
 assert T==0x3529f0 and A==0x352d00
 assert struct.unpack_from('>I',d,fileoff(0x8036c770+0x2c*4))[0]==0x800fee8c
 assert struct.unpack_from('>I',d,fileoff(0x8036f778+0xbe*4))[0]==0x80102c08
 assert struct.unpack_from('>HH',d,fileoff(0x805653d8,4))==(256,80)
 # GX setup, pointer, byte-to-rect stride, second renderer loop same lookup.
 # These instructions are guarded by complete DOL SHA and remain untouched.
 assert d[fileoff(0x801a2324,4):fileoff(0x801a2324,4)+4]==bytes.fromhex('38846c20')
 assert d[fileoff(0x801a2334,4):fileoff(0x801a2334,4)+4]==bytes.fromhex('38e00002')
 assert d[fileoff(0x801a2a94,4):fileoff(0x801a2a94,4)+4]==bytes.fromhex('3803ffe0')
 assert d[fileoff(0x801a2f28,4):fileoff(0x801a2f28,4)+4]==bytes.fromhex('3803ffe0')
 assert d[fileoff(0x801a2364,8):fileoff(0x801a2364,8)+8]==bytes.fromhex('3880000138a00001')
 out=bytearray(d);spans=[];changed=0
 for e in nodes:
  assert set(e.attrib)=={'offset','original','value'}
  a=int(e.attrib['offset'],0);old=bytes.fromhex(e.attrib['original']);new=bytes.fromhex(e.attrib['value'])
  assert 0<len(old)==len(new)<=512 and old!=new
  o=fileoff(a,len(old));b=o+len(old);assert T<=o<b<=END and d[o:b]==old
  assert not spans or spans[-1][1]<=o;spans.append((o,b));out[o:b]=new;changed+=sum(x!=y for x,y in zip(old,new))
 assert spans and out[:T]==d[:T] and out[END:]==d[END:]
 rr=[struct.unpack_from('>4h',d,T+8*i) for i in range(96)]
 uu=[struct.unpack_from('>4h',out,T+8*i) for i in range(99)]
 def pixel(data,x,y):
  x=max(0,min(255,x));y=max(0,min(79,y))
  return data[A+((y//4)*32+x//8)*32+(y%4)*8+x%8]
 halos=set()
 for old,new in zip(rr,uu):
  x,y,z,w=old;u,v,s,t=new;dx=u-x
  assert v==y and t==w and s-z==dx and 0<=min(u,s)<max(u,s)<=256 and 0<=min(v,t)<max(v,t)<=80
  for yy in range(min(y,w)-1,max(y,w)+1):
   for xx in range(min(x,z)-1,max(x,z)+1):
    assert pixel(d,xx,yy)==pixel(out,xx+dx,yy),('native UV/linear halo changed',old,new,xx,yy)
    halos.add((max(0,min(255,xx+dx)),max(0,min(79,yy))))
 assert all((a==b)==(c==e) for a,c in zip(rr,uu) for b,e in zip(rr,uu)), 'original aliases changed'
 assert not any(d[T+96*8:A])
 for i,(x,y,z,w) in enumerate(uu[96:]):
  assert (x,y,z,w)==(225,2+16*i,239,16+16*i)
  assert all((xx,yy) not in halos for xx in range(x,z) for yy in range(y,w))
  # Exactly three nonblank native alpha masks; original white intensity.
  vals=[pixel(out,xx,yy) for yy in range(y,w) for xx in range(x,z)]
  assert all(v&15==15 for v in vals) and any(v>>4 for v in vals)
  # Compare each new letter body to native donor C/O/U independently
  # using nearest-row resampling (producer uses Lanczos).
  sx,sy,_,_=rr[ord('COU'[i])-32];bh=10 if i==0 else 11;dy=0 if i==0 else 3
  err=sum(abs((pixel(d,sx+xx,sy+min(13,round((yy+.5)*14/bh-.5)))>>4)-(pixel(out,x+xx,y+dy+yy)>>4)) for yy in range(bh) for xx in range(14))
  assert err/(bh*14*15)<0.08,('new glyph body does not match native donor',i)
  if i==0:assert any(pixel(out,xx,yy)>>4 for yy in range(y+10,w) for xx in range(x,z))
  else:
   assert all(pixel(out,xx,y)>>4 for xx in (228,229,234,235))
   assert all(pixel(out,xx,y+2)==15 for xx in range(x,z))
  halos.update((xx,yy) for yy in range(y-1,w+1) for xx in range(x-1,z+1))
 assert not any((x,0) in halos for x in range(8))
 assert all(pixel(out,x,y)==pixel(d,x,y) for y in range(48,80) for x in range(256))
 assert len({tuple(pixel(out,xx,yy) for yy in range(y,w) for xx in range(x,z)) for x,y,z,w in uu[96:]})==3
 print('SEQ native font HATA 0 | 96 previous rectangles + linear halos, 3 Turkish glyphs,',len(spans),'guarded data ranges,',changed,'changed bytes; DOL code unchanged')
