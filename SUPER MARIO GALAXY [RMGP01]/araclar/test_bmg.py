import struct
import unittest
from yama_uret import bmg_ayir, bmg_yaz, bmg_kodla

def fixture():
    h = bytearray(b'MESGbmg1' + b'\0'*24)
    struct.pack_into('>I', h, 12, 4)
    inf = bytearray(b'INF1'+b'\0'*68)
    struct.pack_into('>IHH', inf, 4, len(inf), 3, 12)
    for i, off in enumerate((0, 2, 4)):
        struct.pack_into('>I', inf, 32+12*i+8, off)
    # Offset zero absent, offset two real empty, offset four command with
    # embedded zero followed by printable A.
    data = b'\0\0\0\0'+bytes.fromhex('001a08000000003200410000')
    data += b'\0'*(-(8+len(data))%32)
    dat = b'DAT1'+struct.pack('>I',8+len(data))+data
    # align INF1 as source files do
    inf += b'\0'*(-len(inf)%32)
    struct.pack_into('>I', inf,4,len(inf))
    struct.pack_into('>I',h,8,len(h)+len(inf)+len(dat))
    return bytes(h)+bytes(inf)+dat+b'FLW1'+struct.pack('>I',32)+b'\0'*24

class BMGTests(unittest.TestCase):
    def test_roundtrip_empty_escapes_and_flow(self):
        a=bmg_ayir(fixture())
        self.assertEqual(a['msgs'][2], ('[[0]]A',[bytes.fromhex('001a080000000032')]))
        b=bmg_ayir(bmg_yaz(a,['','','Ğ[[0]]']))
        self.assertEqual([x==0 for x in b['offsets']],[True,False,False])
        self.assertEqual(b['msgs'][2][0],'Ğ[[0]]')
        self.assertEqual(b['total']%32,0)
        self.assertEqual(a['b'][a['total']:],b['b'][b['total']:])
    def test_missing_duplicate_or_raw_control_rejected(self):
        esc=[bytes.fromhex('001a06030000')]
        for txt in ('none','[[0]][[0]]','[[1]]','[[0]]\x00'):
            with self.assertRaises(ValueError):
                bmg_kodla(txt,esc)
    def test_missing_slot_rejects_translation(self):
        with self.assertRaises(ValueError):
            bmg_yaz(bmg_ayir(fixture()),['new','','[[0]]A'])
if __name__=='__main__':
    unittest.main()
