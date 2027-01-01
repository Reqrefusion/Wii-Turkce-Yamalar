import struct as S
import unittest
from yama_uret import pack_table, CONTROL, be, file_hash, SOURCE, font_parts, font_patch, glyph, header, unpack, validate_resource_scope

class NativeTests(unittest.TestCase):
    def test_suffix_share_rebuild(self):
        # Second pointer references a suffix inside the first physical string.
        raw = bytearray(52)
        S.pack_into(">III", raw, 0, 1, 1, 2)
        S.pack_into("<III", raw, 12, 28, 36, 44)
        S.pack_into(">2I", raw, 28, 52, 58)
        S.pack_into(">2I", raw, 36, 123, 456)
        S.pack_into(">2I", raw, 44, 64, 68)
        raw.extend("hello".encode("utf-16-be") + b"\0\0")
        raw.extend(b"a\0\0\0b\0\0\0")
        result = pack_table(raw, {"hello": "merhaba", "lo": "son"})
        def decode(pos):
            end=pos
            while result[end:end+2] != b"\0\0":
                end += 2
            return result[pos:end].decode("utf-16-be")
        self.assertEqual(decode(be(result,28)), "merhaba")
        self.assertEqual(decode(be(result,32)), "son")
        self.assertEqual(result[36:44], raw[36:44])
        self.assertEqual(result[be(result,44):], b"a\0\0\0b\0\0\0")
    def test_controls(self):
        source = "} ACCEPT\n&nbtsp;>&nbtsp; DELETE %u"
        translated = "} KABUL\n&nbtsp;>&nbtsp; SİL %u"
        self.assertEqual(CONTROL.findall(source), CONTROL.findall(translated))
        self.assertNotEqual(CONTROL.findall(source), CONTROL.findall(translated.replace("&nbtsp;", "")))
    @unittest.skipUnless(SOURCE.is_file(), "Local original packfile required")
    def test_real_font_atlases(self):
        with SOURCE.open("rb") as fp:
            _, entries = header(fp)
            for index, kind in [(20,"ui"),(346,"subtitle")]:
                _, before, _ = unpack(fp,*entries[index])
                after = font_patch(before,kind)
                validate_resource_scope(before,after)
                fo,fs,so,ss,atlas,pal = font_parts(after,kind)
                for ch in "ÇĞİÖŞÜçğıöşü":
                    self.assertTrue(any(any(row) for row in glyph(after,fo,so,atlas,ch)[5]))
if __name__ == "__main__":
    unittest.main()
