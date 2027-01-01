"""R7GPAF mesaj formatı ve çeviri gerileme testleri."""
import unittest
from yama_uret import msg_oku, msg_yaz, metin_paketle, MESAJ_DOSYALARI


class MessageTests(unittest.TestCase):
    def fixture(self):
        en = "\x0e04Attack \x1001"
        raw = [en.encode("utf-16-be"), b""]
        sources = {fn: msg_yaz(raw) for fn in MESAJ_DOSYALARI}
        rows = [{"Dosya":fn, "Sira":str(i), "EN":s, "TR":t}
                for fn in MESAJ_DOSYALARI for i,(s,t) in enumerate([(en,"\x0e04Saldırı \x1001"),("","")])]
        return sources, rows

    def test_roundtrip(self):
        src, rows = self.fixture()
        dst = metin_paketle(src, rows)
        for fn in MESAJ_DOSYALARI:
            self.assertEqual([x.decode("utf-16-be") for x in msg_oku(dst[fn])], ["\x0e04Saldırı \x1001", ""])

    def test_lost_control(self):
        src, rows = self.fixture()
        rows[0]["TR"] = "04Saldırı 01"
        with self.assertRaises(ValueError):
            metin_paketle(src, rows)

    def test_reordered_controls(self):
        src, rows = self.fixture()
        rows[0]["TR"] = "\x1001Saldırı \x0e04"
        with self.assertRaises(ValueError):
            metin_paketle(src, rows)

    def test_blank_nonempty(self):
        src, rows = self.fixture()
        rows[0]["TR"] = ""
        with self.assertRaises(ValueError):
            metin_paketle(src, rows)

    def test_duplicate_row(self):
        src, rows = self.fixture()
        with self.assertRaises(ValueError):
            metin_paketle(src, rows+[rows[0]])

    def test_missing_terminator(self):
        src = msg_yaz([b"\x00X"])
        with self.assertRaises(ValueError):
            msg_oku(src[:-2])

    def test_embedded_nul(self):
        with self.assertRaises(ValueError):
            msg_yaz([b"\x00X\x00\x00"])

if __name__ == "__main__":
    unittest.main()
