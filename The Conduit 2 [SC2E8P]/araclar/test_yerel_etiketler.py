import unittest
import yama_uret as y


class FormatTests(unittest.TestCase):
    def test_controller_and_layout(self):
        for token in ("<SHOOT>", "<br>", "<PICKUP_WEAPON/RELOAD>", "<*0>", "%s"):
            self.assertTrue(y.format_ok("test", token + " now", token + " şimdi"))
            self.assertFalse(y.format_ok("test", token, "<ateş et>"))

    def test_reviewed_text(self):
        key = "Achievements-Level_Desc-7"
        source = y.PROSE[key]
        self.assertTrue(y.format_ok(key, source, "<Öğrendiklerini kullan.>"))
        for broken in (source, "<SHOOT>", "Eksik", "<>", "<%d>", "<X><Y>"):
            self.assertFalse(y.format_ok(key, source, broken))

    def test_all_reviewed_keys(self):
        rows, _ = y.input_rows()
        for key in y.PROSE:
            self.assertNotIn(y.PROSE[key], rows[key]["TR"])
