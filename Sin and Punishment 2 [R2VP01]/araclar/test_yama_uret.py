"""R2VP01 DOL yerelleştirme gerileme testleri."""
import struct
import unittest

from yama_uret import dol_isle, EN_START, EN_END, HACIMLER, PRESERVE


class DolTests(unittest.TestCase):
    def source(self):
        data = bytearray(EN_END + 16)
        # Tek bir veri bölümü; 0x100 ve 0x104 gerçek işaretçi yuvaları.
        struct.pack_into(">I", data, 0x1c, 0x100)
        struct.pack_into(">I", data, 0x64, 0x80000000)
        struct.pack_into(">I", data, 0xac, len(data)-0x100)
        text = b"\x01\xff%s\nX"
        data[EN_START:EN_START+len(text)] = text
        for pos in (0x100, 0x104):
            struct.pack_into(">I", data, pos, 0x80000000+EN_START-0x100)
        data[0x2e6500:EN_START] = b"J"*(EN_START-0x2e6500)
        lo, hi = PRESERVE
        data[lo:hi] = b"P"*(hi-lo)
        rows = [{"ID": f"{EN_START:X}", "EN": "⟦01FF⟧%s\nX", "TR": "⟦01FF⟧%s\nŞ"}]
        return bytes(data), rows

    def test_preserves_other_languages(self):
        src, rows = self.source()
        out, report = dol_isle(src, rows)
        self.assertEqual(report["ptr"], 2)
        self.assertEqual(report["kapasite"], 12416)
        self.assertEqual(out[0x2e6500:EN_START], src[0x2e6500:EN_START])
        self.assertEqual(out[PRESERVE[0]:PRESERVE[1]], src[PRESERVE[0]:PRESERVE[1]])
        self.assertEqual(len(out), len(src))
        target = struct.unpack_from(">I", out, 0x100)[0] - 0x80000000 + 0x100
        self.assertEqual(out[target:target+7], b"\x01\xff%s\n\x85E")
        unchanged = bytearray(out)
        for lo, hi in HACIMLER:
            unchanged[lo:hi] = src[lo:hi]
        unchanged[0x100:0x108] = src[0x100:0x108]
        self.assertEqual(unchanged, src)

    def test_native_wide_pointers_are_not_repacked(self):
        src, rows = self.source();src=bytearray(src)
        for pos,off,txt in [(0x108,0x2e8f04,'Wide title'),(0x10c,0x2e8f20,'Wide slogan')]:
            q=txt.encode('utf-16-be')+bytes(2);src[off:off+len(q)]=q
            struct.pack_into('>I',src,pos,0x80000000+off-0x100)
            rows.append({'ID':f'{off:X}','EN':txt,'TR':txt})
        out,report=dol_isle(bytes(src),rows)
        self.assertEqual(report['ptr'],2);self.assertEqual(report['wide_ptr'],2)
        self.assertEqual(out[0x108:0x110],src[0x108:0x110]);self.assertEqual(out[PRESERVE[0]:PRESERVE[1]],src[PRESERVE[0]:PRESERVE[1]])
        rows[-1]['TR']='wrong'
        with self.assertRaises(ValueError):dol_isle(bytes(src),rows)

    def test_checks_placeholder_order(self):
        src, rows = self.source()
        rows[0]["TR"] = "%s⟦01FF⟧\nŞ"
        with self.assertRaises(ValueError):
            dol_isle(src, rows)

    def test_checks_newlines(self):
        src, rows = self.source()
        rows[0]["TR"] = "⟦01FF⟧%s Ş"
        with self.assertRaises(ValueError):
            dol_isle(src, rows)

    def test_no_overflow_into_japanese(self):
        src, rows = self.source()
        rows[0]["TR"] = "⟦01FF⟧%s\n"+"A"*12500
        with self.assertRaises(ValueError):
            dol_isle(src, rows)

if __name__ == "__main__":
    unittest.main()
