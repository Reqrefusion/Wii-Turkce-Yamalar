"""In-memory native editable mask regression checks; no source or yama writes."""
import unittest,json
from unittest.mock import patch
import font_native as F
import menu_font_assets as M
import home_assets as A
import home as H
from format import S,archive
from home_dogrula import archive as u8
class Assets(unittest.TestCase):
 def test_menu_rgba_one_byte(self):
  items=archive((S/'files/MENU.MIX').read_bytes());old=F.patch_fonts(items);orig=M.load_face
  def changed(i,m,t):
   f=orig(i,m,t)
   if i==F.FONT_IDS[0]:
    g,box=f[F.NEW[0]];a,r,b,c=g[0][0];g[0][0]=(a^1,r,b,c)
   return f
  with patch.object(M,'load_face',changed):new=F.patch_fonts(items)
  self.assertEqual(set(old),set(new));self.assertEqual(sum(a!=b for i in old for a,b in zip(old[i],new[i])),1)
 def test_home_native_i4_one_byte(self):
  r=next(r for r in H.labels() if H.u32(next(v for k,v in u8((H.SOURCE/r['path']).read_bytes()).items() if k.rsplit('/',1)[-1]==r['member']),24)==0);raw=next(v for k,v in u8((H.SOURCE/r['path']).read_bytes()).items() if k.rsplit('/',1)[-1]==r['member']);old=A.build_label(raw,r);read=A.read_png
  def changed(*args):
   a=bytearray(read(*args));a[0]=17 if not a[0] else 0;return bytes(a)
  with patch.object(A,'read_png',changed):new=A.build_label(raw,r)
  self.assertEqual(sum(x!=y for x,y in zip(old,new)),1)
 def test_home_rfnt_one_byte(self):
  path=next(x for x in H.inventory() if x.endswith('homeBtn_ENG.arc'));raw=next(v for v in u8((H.SOURCE/path).read_bytes()).values() if v[:4]==b'RFNT');text=''.join(r['TR'] for r in H.strings());old=H.font_patch(raw,text);orig=A.rfnt_masks
  def changed(d,a):
   masks=orig(d,a);q=next(iter(masks.values()));q[0][0]^=1;return masks
  with patch.object(A,'rfnt_masks',changed):new=H.font_patch(raw,text)
  self.assertEqual(sum(x!=y for x,y in zip(old,new)),1)
if __name__=='__main__':unittest.main()
