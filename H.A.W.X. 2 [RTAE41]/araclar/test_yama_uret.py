import csv
import struct
import unittest
from yama_uret import INI, CSV, ccd_isle, tr_enc


class CCDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = INI.read_bytes()
        with CSV.open(encoding="utf-8-sig", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.n = struct.unpack_from(">I", cls.src, 4)[0]
        cls.rs = struct.unpack_from(">I", cls.src, 28)[0]
        cls.pool = cls.rs + cls.n * 44

    def text(self, b, ptr):
        self.assertTrue(self.pool <= ptr < len(b))
        self.assertTrue(ptr == self.pool or b[ptr-1] == 0)
        return b[ptr:b.index(0, ptr)]

    def test_round_trip_actual(self):
        out, _ = ccd_isle(self.src, self.rows)
        self.assertEqual(self.src[4:self.rs], out[4:self.rs])
        self.assertEqual(self.text(self.src, struct.unpack_from(">I", self.src)[0]),
                         self.text(out, struct.unpack_from(">I", out)[0]))
        for i, row in enumerate(self.rows):
            a = struct.unpack_from(">11I", self.src, self.rs + i * 44)
            b = struct.unpack_from(">11I", out, self.rs + i * 44)
            self.assertEqual(a[1:7], b[1:7])
            self.assertEqual([self.text(self.src, a[k]) for k in (0,7,8,9)],
                             [self.text(out, b[k]) for k in (0,7,8,9)])
            self.assertEqual(self.text(self.src, a[10]).decode("cp1252"), row["EN"])
            self.assertEqual(self.text(out, b[10]), tr_enc(row["TR"]))

    def test_pool_offset_collision_is_not_pointer(self):
        shifted = next(v for v in range(self.pool+1, len(self.src))
                       if self.src[v-1] == 0 and self.src[v] != 0)
        changed = bytearray(self.src)
        struct.pack_into(">I", changed, self.rs + 4, shifted)
        out, _ = ccd_isle(bytes(changed), self.rows)
        self.assertEqual(struct.unpack_from(">I", out, self.rs + 4)[0], shifted)


if __name__ == "__main__":
    unittest.main()
