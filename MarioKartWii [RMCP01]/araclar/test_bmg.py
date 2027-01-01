#!/usr/bin/env python3
"""MKWii BMG kontrol komutları için regresyon testleri (orijinal oyun dosyası gerekmez)."""
import struct
import unittest

import yama_uret as tool


def fixture(messages):
    # INF1: 8 byte records, DAT1: offset 0 absent, 16-bit text, MID1 IDs.
    inf = bytearray(b"INF1" + b"\x00" * 12)
    struct.pack_into(">HH", inf, 8, len(messages), 8)
    payload = bytearray(b"\x00\x00")
    for i, message in enumerate(messages):
        off = 0
        if message is not None:
            off = len(payload)
            payload.extend(struct.pack(">" + "H" * len(message), *message))
            payload.extend(b"\x00\x00")
        inf.extend(struct.pack(">II", off, 0xAA000000 + i))
    inf.extend(b"\x00" * (-len(inf) & 0x1F))
    struct.pack_into(">I", inf, 4, len(inf))
    payload.extend(b"\x00" * (-(8 + len(payload)) & 0x1F))
    dat = b"DAT1" + struct.pack(">I", 8 + len(payload)) + payload
    mid = bytearray(b"MID1" + b"\x00" * 12)
    struct.pack_into(">H", mid, 8, len(messages))
    for i in range(len(messages)):
        mid.extend(struct.pack(">I", 9000 + i))
    mid.extend(b"\x00" * (-len(mid) & 0x1F))
    struct.pack_into(">I", mid, 4, len(mid))
    hdr = bytearray(b"MESGbmg1" + b"\x00" * 24)
    struct.pack_into(">II", hdr, 8, len(hdr) + len(inf) + len(dat) + len(mid), 3)
    hdr[16] = 2
    return bytes(hdr + inf + dat + mid)


class BMGTests(unittest.TestCase):
    def test_escape_includes_null_newline_ascii_and_suffix(self):
        # Command 0x001A0800 0000 0032 contains NUL then printable '2'.
        # Second command includes literal LF; it must not split the token.
        first = [0x001A, 0x0800, 0, 0x0032, 0x001A, 0x0600, 0x000A, ord("X")]
        second = [0x001A, 0x0800, 0, 0x0033, 0x001A, 0x0600, 0x000A, ord("X")]
        src = fixture([None, first, second, [], [ord("A"), 0x000A, ord("B")]])
        msgs, _ = tool.bmg_oku(src)
        self.assertEqual(msgs, [None, first, second, [], [ord("A"), 10, ord("B")]])
        k1 = "⟦001A080000000032001A0600000A⟧X"
        k2 = "⟦001A080000000033001A0600000A⟧X"
        self.assertEqual(tool.units_disp(first), k1)
        self.assertEqual(tool.units_disp(second), k2)
        self.assertNotEqual(k1, k2)
        self.assertEqual(tool.disp_units(k1), first)
        self.assertEqual(tool.source_keys({"Common.bmg": src}), {k1, k2, "A\nB"})
        translated = {k1: k1[:-1] + "Ş", k2: k2[:-1] + "İ", "A\nB": "Ö\nÜ"}
        result = tool.bmg_yaz(src, translated)
        tool.bmg_dogrula(src, result, translated)
        output_msgs, output_mid = tool.bmg_oku(result)
        self.assertIsNone(output_msgs[0])
        self.assertEqual(output_msgs[1], first[:-1] + [ord("Ş")])
        self.assertEqual(output_msgs[2], second[:-1] + [ord("İ")])
        self.assertEqual(output_msgs[3], [])
        self.assertEqual(output_msgs[4], [ord("Ö"), 10, ord("Ü")])
        self.assertEqual(output_mid % 32, 0)
        self.assertEqual(struct.unpack_from(">I", result, 0x20 + 16)[0], 0)
        self.assertGreater(struct.unpack_from(">I", result, 0x20 + 24)[0], 0)

    def test_malformed_control_and_hex(self):
        with self.assertRaises(ValueError):
            tool.bmg_oku(fixture([[0x001A, 0x0300]]))
        with self.assertRaises(ValueError):
            tool.disp_units("⟦123⟧")
        with self.assertRaises(ValueError):
            morphed = fixture([[0x001A, 0x0800, 0, 0x0032]])
            tool.bmg_yaz(morphed, {"⟦001A080000000032⟧": "⟦001A080000000033⟧"})

    def test_actual_utf16_not_ascii_canonical_comparison(self):
        src = fixture([[ord("A")]])
        out = tool.bmg_yaz(src, {"A": "Türkçe"})
        tool.bmg_dogrula(src, out, {"A": "Türkçe"})
        with self.assertRaises(RuntimeError):
            tool.bmg_dogrula(src, out, {"A": "Yanlış"})


if __name__ == "__main__":
    unittest.main()
