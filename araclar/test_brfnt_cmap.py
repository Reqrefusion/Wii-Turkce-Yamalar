"""CMAP scan record regression tests."""
import struct
import unittest
from brfnt_kapsama import cmap_oku

def scan(pairs, count=None, pad=0):
    data=bytearray(b"CMAP")+struct.pack(">IHHHHIH",22+4*len(pairs)+pad,0,0xffff,2,0,0,len(pairs) if count is None else count)
    for code,glyph in pairs:data+=struct.pack(">HH",code,glyph)
    data+=bytes(pad)
    return bytes(data)

class CmapTests(unittest.TestCase):
    def test_count_and_code_glyph_order(self):
        b=scan([(0x20,0),(0x22,1),(0x11f,42)],pad=2)
        self.assertEqual(cmap_oku(b,[("CMAP",0,len(b))]),{0x20:0,0x22:1,0x11f:42})
    def test_count_bounds(self):
        b=scan([(0x20,0)],count=2)
        with self.assertRaises(ValueError): cmap_oku(b,[("CMAP",0,len(b))])
    def test_missing_and_padding_entries(self):
        b=scan([(0x20,0),(0x11f,0xffff)],pad=2)
        self.assertEqual(cmap_oku(b,[("CMAP",0,len(b))]),{0x20:0})
if __name__=="__main__": unittest.main()
