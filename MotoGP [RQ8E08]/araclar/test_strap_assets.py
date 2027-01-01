"""In-memory GFX text mask edit changes a single native texel byte only."""
import unittest,csv
from unittest.mock import patch
import strap_native as S
import strap_assets as A
class StrapAssets(unittest.TestCase):
 def test_edit_single_native_byte(self):
  b=S.SOURCE.read_bytes();entries=list(S.directory(b))
  with (S.ROOT/'ceviri/strap.csv').open(encoding='utf8') as f:r=next(csv.DictReader(f))
  i=int(r['targets'].split(';')[0]);off,n=entries[i];d=b[off:off+n];start,old=S.render(d,r);orig=A.load_mask
  def edited(data,row):
   im=orig(data,row);r,g,b,a=im.getpixel((0,0));im.putpixel((0,0),(r^1,g,b,a));return im
  with patch.object(A,'load_mask',edited):p,new=S.render(d,r)
  self.assertEqual(p,start);self.assertEqual(len(new),len(old));self.assertEqual(sum(a!=b for a,b in zip(old,new)),1)
if __name__=='__main__':unittest.main()
