import unittest
from yama_uret import metin_donustur

class TextTests(unittest.TestCase):
    def test_inner_quotes_and_malformed_record_preserve_neighbors(self):
        src = b'\xef\xbb\xbf1\t"inner "quoted" words"\r\n2\t"missing close\n3\t"normal"\r\n4\tunquoted source"\n5\t"original" // note\r\n'
        out, count = metin_donustur(src, {"1":"bir","2":"iki","3":"uc","4":"dort"}, set("abcdefghijklmnopqrstuvwxyz "))
        self.assertEqual(out, b'\xef\xbb\xbf1\t"bir"\r\n2\t"iki"\n3\t"uc"\r\n4\t"dort"\n5\t"original" // note\r\n')
        self.assertEqual(count, 4)

    def test_multiline_and_comment(self):
        src = b'1 "old\r\ncontinuation"\r\n2 "next" // note\n3 "keep"\r\n'
        self.assertEqual(metin_donustur(src, {"1":"one","2":"two"}, set("onetw"))[0],
                         b'1 "one"\r\n2 "two" // note\n3 "keep"\r\n')

    def test_markup_is_not_font_text(self):
        src = b'1 "original"\r\n'
        tr = {"1":"~0\u00fd~~"}
        self.assertIn("~0\u00fd~~".encode("utf-8"), metin_donustur(src, tr, set())[0])
        with self.assertRaises(ValueError):
            metin_donustur(src, {"1":"\u00fd"}, set())

    def test_strict_source_control_sequence(self):
        src = b'1 "Press [x] then %i"\r\n'
        with self.assertRaises(AssertionError):
            metin_donustur(src, {"1":"[X] %i"},set("[]X%i "),strict=True)
        with self.assertRaises(AssertionError):
            metin_donustur(src, {"1":"[x]"},set("[]x"),strict=True)
        self.assertEqual(metin_donustur(src, {"1":"[x] %i"},set("[]x%i "),strict=True)[0],
                         b'1 "[x] %i"\r\n')

if __name__ == "__main__":
    unittest.main()
