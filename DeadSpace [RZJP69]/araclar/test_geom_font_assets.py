"""In-memory exact font reproduction and one editable pixel change; no writes."""
import unittest,io
from PIL import Image
import geom_font_assets as A
import yama_uret as y
class FontTests(unittest.TestCase):
 def test_default_exact(self):
  s=A.SOURCE.read_bytes();q=A.native(A.PATCH.read_bytes());self.assertEqual(y.font_patch(s),q);self.assertEqual(y.font_patch(s,generated=True),q)
 def test_one_pixel(self):
  s=A.SOURCE.read_bytes();m=A.load_masks(s);old=y.font_patch(s,masks=m);target=next(iter(m));m[target][0][0]^=1;new=y.font_patch(s,masks=m)
  self.assertEqual(len(old),len(new));self.assertEqual(sum(a!=b for a,b in zip(old,new)),1);_,x,yy,w,h=y.glyph_pos(old,target);self.assertNotEqual(old[y.atlas_index(x,yy)+160],new[y.atlas_index(x,yy)+160])
 def test_bad_png_mode(self):
  b=io.BytesIO();Image.new('RGB',(2,2)).save(b,format='PNG');
  with self.assertRaises(AssertionError):A.read_png(b.getvalue(),2,2)
if __name__=='__main__':unittest.main()
