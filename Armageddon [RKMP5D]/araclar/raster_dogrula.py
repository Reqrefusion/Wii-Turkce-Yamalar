"""Independent nested SEC verification of the 11 locally sourced text-only GX CI8 label edits."""
import hashlib,struct
import numpy as np
from ssf_codec import entries
from font_native import rgba,pal
import raster_native as R
def verify_member(name,outer,old,new):
 assert len(old)==len(new)
 oe,ne=entries(old),entries(new);assert oe==ne
 rr={int(r['inner']):r for r in R.target_rows(name,outer)};assert rr
 expected=bytearray(old);changed=0
 for i,(t,o,l,m) in enumerate(oe):
  a,b=old[o:o+l],new[o:o+l]
  if i not in rr:assert a==b,(name,outer,i);continue
  r=rr[i];assert t==2 and hashlib.sha256(a).hexdigest()==r['sha256']
  w,h=struct.unpack_from('>HH',a,0x80);assert len(a)==len(b)==0x300+w*h
  assert a[:0xa0]==b[:0xa0] and a[0xa0+w*h:]==b[0xa0+w*h:]
  x0,y0,x1,y1=R.rect(r);P=[rgba(v) for v in pal(a,w,h)];seen=0;ink=0
  for y in range(h):
   for x in range(w):
    p=0xa0+((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8;v,z=a[p],b[p]
    if x0<=x<x1 and y0<=y<y1:
     if v!=z:assert P[v][3]>0 or P[z][3]>0
     seen+=v!=z;ink+=P[z][3]>0
    else:assert v==z,(name,outer,i,x,y)
  assert seen>50 and ink>50
  expected[o:o+l]=b;changed+=seen
  assert R.patch_texture(a,r)==b
 assert bytes(expected)==new
 print('RASTER HATA 0',name,outer,len(rr),'labels',changed,'changed CI8 indices; original palette, outside bytes and nested structure preserved')
 return changed

