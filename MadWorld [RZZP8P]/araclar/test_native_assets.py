"""In-memory editable input tests; no source/yama writes."""
import unittest,io,csv,collections
from unittest.mock import patch
from PIL import Image
import madworld_codec as C
import mtd_assets as M
import ui_assets as U
import font_native as F
import native_patch as N
import idd_ui as I
import strap as S
class NativeAssets(unittest.TestCase):
 def test_mtd_single_index_edit(self):
  rows=N.read_csv();bank=F.template_bank();name,ms,mt,db,fb,parts=next(C.packs());texts=[r['TR'] for r in rows if r['pack']==name and r['TR'] and r['TR']!=r['EN']];old=F.expand(name,fb,texts,bank)[0];orig=M.glyph_inputs
  def modified(n,d,missing):
   q=orig(n,d,missing);im,metric=next(iter(q.values()));im.putpixel((0,0),im.getpixel((0,0))^1);return q
  with patch.object(M,'glyph_inputs',modified):new=F.expand(name,fb,texts,bank)[0]
  self.assertEqual(len(new),len(old));self.assertEqual(sum(a!=b for a,b in zip(new,old)),1)
 def test_idd_one_index_edit(self):
  name,rs=next(iter(I.load(C.ROOT).items()));raw=(C.SOURCE/'files/subscr'/name).read_bytes();old=U.idd_apply(raw,rs);v=U.read_idd_png;changed=False
  def modified(data,pal,size):
   nonlocal changed
   q=bytearray(v(data,pal,size))
   if not changed:
    choices=[i for i,c in enumerate(pal) if c[3] and c[:3]==(255,255,255) and i!=q[0]];q[0]=choices[0];changed=True
   return bytes(q)
  with patch.object(U,'read_idd_png',modified):new=U.idd_apply(raw,rs)
  self.assertTrue(changed);self.assertEqual(sum(a!=b for a,b in zip(new,old)),1)
 def test_cmpr_edit_stays_inside_roi(self):
  groups=collections.defaultdict(list)
  with (C.ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:
   for r in csv.DictReader(f):groups[r['file']].append(r)
  name,rs=next(iter(groups.items()));raw=(C.SOURCE/'files/strap'/name).read_bytes();old=U.strap_apply(raw,rs);folder,plan=U.load();g=plan['strap'][U.key(rs[0])];target=folder/g['mask'];op=Image.open
  with op(target) as im:q=im.copy()
  for y in range(4):
   for x in range(4):q.putpixel((x,y),(0,0,0,255))
  bio=io.BytesIO();q.save(bio,format='PNG');edit=bio.getvalue()
  def altered(path,*args,**kw):return op(io.BytesIO(edit),*args,**kw) if path==target else op(path,*args,**kw)
  with patch.object(Image,'open',altered):new=U.strap_apply(raw,rs)
  w,h,o,box=U.strap_source(raw,rs[0]);x,y,X,Y=box;allowed={p+k for yy in range(y,Y,4) for xx in range(x,X,4) for p in [S.loc(w,o,xx,yy)] for k in range(8)}
  diff={i for i,(a,b) in enumerate(zip(old,new)) if a!=b};self.assertTrue(diff);self.assertTrue(diff<=allowed)
if __name__=='__main__':unittest.main()
