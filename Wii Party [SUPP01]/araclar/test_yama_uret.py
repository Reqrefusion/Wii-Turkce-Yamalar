import csv
import struct
import unittest
from yama_uret import MESS, CSV, BLOB_BAS, mess_isle


class XMSGTests(unittest.TestCase):
    def test_blob_relocation(self):
        src = MESS.read_bytes()
        with CSV.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for extra in ("", " EXTRA TEXT"):
            changed = [dict(r) for r in rows]
            changed[0]["TR"] += extra
            out, _ = mess_isle(src, changed)
            delta = len(out) - len(src)
            self.assertNotEqual(delta, 0)
            self.assertEqual(src[BLOB_BAS:], out[BLOB_BAS + delta:])
            for i in range(struct.unpack_from(">I",src,8)[0]):
                a = struct.unpack_from(">4I",src,12+16*i)
                b = struct.unpack_from(">4I",out,12+16*i)
                self.assertEqual((a[0],a[2]), (b[0],b[2]))
                self.assertEqual(a[3]+delta,b[3])
                self.assertEqual(src[a[3]:],out[b[3]:])
