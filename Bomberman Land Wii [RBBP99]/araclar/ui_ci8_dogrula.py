"""Independent source CI8 tiled addresses and palette/region proof, preserving composed RGBA layer."""
import collections
import atlas_incele as atlas
import ui_ci8 as ci
def verify_ci8(old,new,rr):
 assert len(old)==len(new);a={t[:2]:t for t in atlas.tpl(old)};b={t[:2]:t for t in atlas.tpl(new)};assert a.keys()==b.keys()
 restored=bytearray(new);groups=collections.defaultdict(list)
 for r in rr:groups[ci.key(r)].append(r)
 pixels=labels=0
 for k,rr in groups.items():
  s=a[k];t=b[k];assert s[:6]==t[:6] and s[7:]==t[7:] and s[4]==9
  assert all(atlas.identity(s)==r['sha'] and s[2:5]==(int(r['width']),int(r['height']),9) for r in rr)
  W,H=s[2:4];orig=s[6];patched=t[6];expected=bytearray(orig);pal=ci.palette(s)
  seen=set()
  for r in rr:
   label=ci.indices(s,r);labels+=1
   n=0
   for (x,y),index in label.items():
    off=((y//4)*(W//8)+x//8)*32+(y&3)*8+(x&7)
    assert off not in seen;seen.add(off)
    expected[off]=index;restored[s[5]+off]=orig[off]
    n+=orig[off]!=patched[off]
    assert 0<=index<len(pal)
   assert n>0;pixels+=n
  assert bytes(expected)==patched
 return bytes(restored),{'labels':labels,'textures':len(groups),'pixels':pixels}
