import csv
import unittest
from yama_uret import CSV, token_kontrol, token_imzasi


class LocalizationMarkers(unittest.TestCase):
    def test_actual_csv(self):
        with CSV.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                token_kontrol(row["EN"], row["TR"], row["ID"])

    def test_missing_wii_and_unsigned_formats_fail(self):
        for marker in ("%z", "%u", "%1", "%2", "%3", "%.1f", "|", "‰", "½", "¤", "π", "§", "√", "Þ", "//"):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                token_kontrol("test " + marker, "test", "test")

    def test_reordered_typed_placeholders(self):
        token_kontrol("[var:X] %u [icon:STAR]", "%u [icon:STAR] [var:X]", 1)
