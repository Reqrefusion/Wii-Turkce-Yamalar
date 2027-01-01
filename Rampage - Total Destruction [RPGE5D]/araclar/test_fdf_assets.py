"""In-memory editable mask change and invalid PNG validation; no writes."""
import unittest,io
import pipeworks as p
import fdf_assets as A
from PIL import Image
class Assets(unittest.TestCase):
 def test_default_matches_current(self):
  plan=A.load()
  for bundle,pairs in p.FONTS.items():
   src=(p.SOURCE/'files'/bundle).read_bytes();dst=(p.ROOT/'yama/riivolution/RPGE5D/files'/bundle).read_bytes()
   for ti,fi in pairs:
    d,x=A.chunk(src,ti);m,_=A.chunk(src,fi);D,X=A.chunk(dst,ti);M,_=A.chunk(dst,fi);self.assertEqual(p.patch_font(m,x,d,plan.masks(bundle,ti,fi,m,x,d)),(M,X,D))
 def test_one_pixel(self):
  plan=A.load()
  for bundle,pairs in p.FONTS.items():
   for ti,fi in pairs:
    src=(p.SOURCE/'files'/bundle).read_bytes();d,x=A.chunk(src,ti);m,_=A.chunk(src,fi);masks=plan.masks(bundle,ti,fi,m,x,d);old=p.patch_font(m,x,d,masks);c=next(iter(masks));im=masks[c];im.putpixel((0,0),im.getpixel((0,0))^1);new=p.patch_font(m,x,d,masks);self.assertEqual((old[0],old[2]),(new[0],new[2]));self.assertEqual(sum(a!=b for a,b in zip(old[1],new[1])),1)
 def test_wrong_mode(self):
  im=Image.new('RGB',(4,4));b=io.BytesIO();im.save(b,format='PNG');
  with self.assertRaises(AssertionError):A.read_png(b.getvalue(),1,(4,4))
if __name__=='__main__':unittest.main()
