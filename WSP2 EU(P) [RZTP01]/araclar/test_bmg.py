import importlib.util
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("wsp2_yama", Path(__file__).with_name("yama_uret.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def fixture():
    # Offset zero is absent; offset 2 is an explicitly empty message.
    esc = bytes.fromhex("001a080200000001")
    payload = b"\0\0\0\0" + "A".encode("utf-16-be") + esc + "B".encode("utf-16-be") + b"\0\0"
    payload += bytes((-(8 + len(payload))) & 31)
    dat = b"DAT1" + struct.pack(">I", 8 + len(payload)) + payload
    inf = b"INF1" + struct.pack(">IHHI", 64, 3, 12, 0)
    for i, off in enumerate((0, 2, 4)):
        inf += struct.pack(">I", off) + bytes([i + 1]) * 8
    inf += bytes(64 - len(inf))
    mid = b"MID1" + struct.pack(">I", 32) + bytes(24)
    hdr = b"MESGbmg1" + struct.pack(">II", 32 + len(inf) + len(dat) + len(mid), 3) + bytes(16)
    return hdr + inf + dat + mid, esc


class BmgTest(unittest.TestCase):
    def test_absent_empty_and_embedded_nul(self):
        data, esc = fixture()
        v = mod.bmg_oku(data)
        self.assertEqual(v["offsets"], [0, 2, 4])
        self.assertEqual(v["mesajlar"], ["", "", "A[[0]]B"])
        out = mod.bmg_yaz(v, ["", "", "Ç[[0]]ş"])
        parsed = mod.bmg_oku(out)
        self.assertEqual(parsed["mesajlar"], ["", "", "Ç[[0]]ş"])
        self.assertEqual(parsed["escapes"], [[], [], [esc]])
        self.assertEqual(parsed["offsets"][0], 0)
        self.assertNotEqual(parsed["offsets"][1], 0)
        self.assertEqual(struct.unpack_from(">I", out, 32 + 64 + 4)[0] % 32, 0)
        self.assertEqual(out[-32:], data[-32:])
        for i in range(3):
            self.assertEqual(out[32 + 16 + i*12 + 4:32 + 16 + i*12 + 12],
                             data[32 + 16 + i*12 + 4:32 + 16 + i*12 + 12])
        with self.assertRaises(ValueError):
            mod.bmg_yaz(v, ["incorrect", "", "A[[0]]B"])

    def test_malformed_escape_rejected(self):
        data, _ = fixture()
        raw = bytearray(data)
        loc = raw.index(b"\x00\x1a", 32 + 64 + 8)
        raw[loc + 2] = 0
        with self.assertRaises(ValueError):
            mod.bmg_oku(bytes(raw))


if __name__ == "__main__":
    unittest.main()
