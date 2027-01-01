"""RTAE41 editable font asset regression tests; no yama data writes."""
import unittest,copy
from PIL import Image
import font_assets as f
import font_marker_check as v
import yama_uret as y
class EditableAssets(unittest.TestCase):
    def source(self,name):
        return [(p/(name+ext)).read_bytes()for ext in ('.off','.tpl')for p in (f.SOURCE,f.PATCH)]
    def test_default_output_exact(self):
        for n in f.NAMES:
            so,bo,st,bt=self.source(n);a,b,_=y.font_isle(n,so,st)
            self.assertEqual((a,b),(bo,bt));v.verify_native_font(n,st,b,so,a)
    def test_mask_edit_applies_only_native_cell(self):
        for n in f.NAMES:
            so,bo,st,bt=self.source(n);p=f.load_plan()[n];cell=next(c for c in p['cells']if c['code']==0x81)
            with Image.open(f.ASSETS/cell['png']) as src:
                src.load();im=src.copy()
            idx=im.getpixel((0,0));alt=next(i for i,_ in enumerate(p['palette_native_values'])if i!=idx)
            im.putpixel((0,0),alt)
            a,b,_=f.build(n,so,st,{0x81:im});self.assertEqual(a,bo)
            off=v.cell_offsets(b,tuple(cell['rect']));delta={i for i,(x,Y)in enumerate(zip(b,bt))if x!=Y}
            # One native pixel has one IA4 byte or two RGB5A3 bytes.
            self.assertTrue(delta);self.assertTrue(delta.issubset(set(off[:1 if p['source_geometry'][2]==2 else 2])))
            v.verify_native_font(n,st,b,so,a,{0x81:im})
            with self.assertRaises(AssertionError):v.verify_native_font(n,st,b,so,a)
    def test_unapproved_palette_edit_rejected(self):
        n=f.NAMES[0];so,bo,st,bt=self.source(n);p=f.load_plan()[n];c=next(c for c in p['cells']if c['code']==0x81)
        with Image.open(f.ASSETS/c['png'])as a:
            a.load();im=a.copy()
        pal=im.getpalette();pal[0]^=1;im.putpalette(pal)
        with self.assertRaises(AssertionError):f.build(n,so,st,{0x81:im})
if __name__=='__main__':unittest.main()

