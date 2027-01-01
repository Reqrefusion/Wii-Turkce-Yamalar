"""RFNA validation: check original maps, metrics and every decoded texture pixel."""
from rfna_font import *
import hashlib
def verify_fonts(source,pkb,pkh):
 oldpkh,fonts=font_entries(source)
 assert pkh==oldpkh and len(pkb)==(source/'font.pkb').stat().st_size
 changes=0;sizepos=len(pkh)-30;offsetpos=len(pkh)-20
 for j,f in enumerate(fonts):
  sz=u16(pkh,sizepos+2*j);o=u32(pkh,offsetpos+4*j)*2048;n=u32(pkb,o+8)
  z=Font(pkb[o:o+n]);assert len(f.blocks)==u16(f.raw,14) and len(z.blocks)==u16(z.raw,14)
  assert n<=sz*2048 and pkb[o+n:o+sz*2048]==bytes(sz*2048-n)
  assert (f.cw,f.ch,f.baseline,f.maxcw,f.ss,f.sh,f.fmt,f.rows,f.cols,f.w,f.h)==(z.cw,z.ch,z.baseline,z.maxcw,z.ss,z.sh,z.fmt,z.rows,z.cols,z.w,z.h)
  assert len(f.metrics)==len(z.metrics) and f.groupnames==z.groupnames
  assert all(z.m[c]==g for c,g in f.m.items()) and set(map(ord,TR))<=set(z.m)
  missing=set(map(ord,TR))-set(f.m);assert set(z.m)-set(f.m)==missing
  assert len({z.m[c] for c in missing})==len(missing)
  gnew={z.m[c] for c in missing};assert gnew<=set(f.free)
  assert all(z.metrics[g]==m for g,m in enumerate(f.metrics) if g not in gnew)
  assert all(z.glyph(g)==f.glyph(g) for g in f.m.values())
  # Whole decoded sheets, including padding and non-glyph data, can only change
  # in the exact pixels of previously verified empty cells assigned above.
  masks=[bytearray(f.ss) for _ in range(f.sh)]
  for c in missing:
   g=z.m[c];assert not any(f.glyph(g)) and any(z.glyph(g)) and z.metrics[g][2]>0
   sh,x,y=f.loc(g);q=masks[sh]
   for yy in range(y,y+f.ch):
    for xx in range(x,x+f.cw):
     k=px_off(xx,yy,f.w,f.fmt)
     q[k]|=255 if f.fmt==2 else (15 if xx%2 else 240)
  for sh,(a,b,mask) in enumerate(zip(f.sheets,z.sheets,masks)):
   assert all((u^v)&~m==0 for u,v,m in zip(a,b,mask))
   if not any(mask):assert f.origcomp[sh]==z.origcomp[sh]
  # Verify pointers and GLGR group masks independently. All previously requested
  # sheets stay loaded, and each group now explicitly includes the new glyph sheets.
  assert [u32(z.finf,16+4*k) for k in range(3)]==[z.tpos+8,z.cpos+8,z.cmaps[0][0]+8]
  for i,(p,q) in enumerate(z.cmaps):assert u32(q,16)==(z.cmaps[i+1][0]+8 if i<len(z.cmaps)-1 else 0)
  words=(f.sh+31)//32;needed={z.loc(g)[0] for g in gnew}
  gf=bytearray(f.glgr);gz=bytearray(z.glgr)
  for i in range(f.sh+1+len(f.cmaps)):
   at=f.lenpos+4*i;gf[at:at+4]=gz[at:at+4]
  for gr in range(f.groupn):
   for k in range(words):
    at=f.maskpos+4*(gr*words+k);v=u32(f.glgr,at);w=u32(z.glgr,at)
    exp=v
    for s in needed:
     if s//32==k:exp|=0x80000000>>(s%32)
    assert w==exp
    gf[at:at+4]=gz[at:at+4]
  assert gf==gz
  changes+=len(missing)
  print('RFNA HATA 0',j,len(missing),'new glyphs',len(f.m),'original mappings retained')
 assert changes==42
 print('RFNA HATA 0: all five native fonts, 42 new glyphs, all original pixels/metrics/PKH sector targets retained.')
 return changes
