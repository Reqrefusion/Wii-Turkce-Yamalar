import unittest
from yama_uret import msbin_oku, msbin_yaz, enc, disp, validate_translation

class TestMsbin(unittest.TestCase):
    def test_roundtrip(self):
        strings = [b"", enc("⟦12010D⟧NNİlerlemeniz?⟦13⟧"),
                   enc("⟦12020C⟧333⟦FF⟧A\nB⟦13⟧")]
        self.assertEqual(msbin_oku(msbin_yaz(strings)), strings)
        self.assertEqual(enc(disp(strings[1])), strings[1])

    def test_printable_parameter(self):
        with self.assertRaises(ValueError):
            validate_translation("⟦12010D⟧NNNo⟦13⟧", "⟦12010D⟧NHayır⟦13⟧")

    def test_order(self):
        with self.assertRaises(ValueError):
            validate_translation("⟦12010D⟧NNNo⟦13⟧", "⟦13⟧Hayır⟦12010D⟧NN")

    def test_end_control(self):
        with self.assertRaises(ValueError):
            validate_translation("⟦12010D⟧NNNo⟦13⟧", "⟦12010D⟧NNHa⟦13⟧yır")

    def test_line_break(self):
        with self.assertRaises(ValueError):
            validate_translation("A\nB", "AB")

    def test_blank(self):
        with self.assertRaises(ValueError):
            validate_translation(" ", "")

    def test_malformed_header(self):
        with self.assertRaises(ValueError):
            msbin_oku(b"\x00")

if __name__ == "__main__":
    unittest.main()
