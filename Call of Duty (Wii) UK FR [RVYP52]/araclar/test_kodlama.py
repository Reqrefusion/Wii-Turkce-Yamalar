import unittest
import yama_uret as y


class EncodingTests(unittest.TestCase):
    def test_turkish_roundtrip(self):
        letters = "ğĞıİşŞ"
        self.assertEqual("".join(y.TR_KARAKTER[b] for b in y.tr_kodla(letters)), letters)
        self.assertEqual(y.tr_kodla("?"), b"?")

    def test_no_silent_substitution(self):
        for text in ("Kilit\u200b aç", "\ufffd", "\u0081"):
            with self.assertRaises(ValueError):
                y.tr_kodla(text)
