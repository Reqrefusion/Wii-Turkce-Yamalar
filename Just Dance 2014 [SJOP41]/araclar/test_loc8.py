"""Regression tests for the localisation repacker."""
import importlib.util
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("jd14_repack", Path(__file__).with_name("yama_uret.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class RepackTests(unittest.TestCase):
    def test_preserve_other_entry_compression_metadata(self):
        entries = [
            dict(flag=0, size=8, zsize=3, ts=0, rel=0, extra=b"", s1=b"files", s2=b"other.bin", crc=123, u2=0),
            dict(flag=0, size=3, zsize=0, ts=0, rel=3, extra=b"", s1=b"loc", s2=b"localisation.loc8", crc=0, u2=0),
        ]
        table_size = 0x30 + sum(44 + len(e["s1"]) + len(e["s2"]) for e in entries)
        head = bytearray(0x30)
        struct.pack_into(">5I", head, 0, 0x50EC12BA, 5, 0, table_size, 2)
        info = dict(ents=entries, base=table_size, header=bytes(head))
        source = bytes(head) + bytes(table_size-0x30) + b"ZIPabc"
        out = m.ipk_yaz(source, info, "localisation.loc8", b"new text")
        parsed = m.ipk_oku(out)["ents"]
        self.assertEqual((parsed[0]["size"], parsed[0]["zsize"], parsed[0]["crc"]), (8, 3, 123))
        self.assertEqual(out[table_size:table_size+3], b"ZIP")
        self.assertEqual((parsed[1]["size"], parsed[1]["zsize"]), (8, 0))
        with self.assertRaises(ValueError):
            m.ipk_yaz(source, info, "missing.loc8", b"text")

    def test_loc8_preserves_unknown_header_and_tail(self):
        src = struct.pack(">3I2I", 1, 42, 1, 123, 3) + b"abc" + b"TAIL"
        n, c, secs, tail = m.loc8_oku(src)
        out = m.loc8_yaz(n, c, secs, tail, {123:b"longer"}, unk=42)
        self.assertEqual(struct.unpack_from(">III", out), (1, 42, 1))
        self.assertEqual(m.loc8_oku(out), (1, 1, [(0, [(123, b"longer")])], b"TAIL"))

    def test_missing_and_reordered_controls_fail(self):
        for source, translation in [
            ("Message", ""), ("[var:X] [var:Y]", "[var:Y] [var:X]"),
            ("#NOAbBTitle", "#NOABBTitle"), ("A\r\nB", "A\nB"),
            ("Press ½", "Press 1/2"),
        ]:
            with self.assertRaises(ValueError):
                m.verify_text(1, source, translation)
        m.verify_text(1, "#NOAbBTitle [var:X]\r\nPress ½", "#NOAbBBaşlık [var:X]\r\n½ tuşuna bas")

    def test_truncated_loc8_fails(self):
        src = struct.pack(">3I2I", 1, 0, 1, 123, 50) + b"abc"
        with self.assertRaises(ValueError):
            m.loc8_oku(src)


if __name__ == "__main__":
    unittest.main()
