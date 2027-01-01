import csv
import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("jdk_yama", Path(__file__).with_name("yama_uret.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class DbleTests(unittest.TestCase):
    def test_unicode_and_explicit_empty(self):
        prefix = b"DBLE" + struct.pack(">III", 2, 2, 2) + b"S\0\0\0" + struct.pack(">II", 13, 22)
        info = {"prefix": prefix, "enc": "utf-16-be", "multi": False, "total": 2}
        payload = mod.checked_dble(info, ["", "Türkçe\nşarkı"])
        read = mod.dble_oku(payload)
        self.assertEqual(read["strings"], ["", "Türkçe\nşarkı"])
        self.assertEqual(read["prefix"], prefix)
        self.assertEqual(mod.dble_yaz(read, read["strings"]), payload)

    def test_csv_preflight(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "strings.csv"
            def write(rows):
                with p.open("w", newline="", encoding="utf-8-sig") as out:
                    w = csv.writer(out)
                    w.writerow(["EN", "TR"])
                    w.writerows(rows)
            write([["A\nB", "Ç\nŞ"]])
            self.assertEqual(mod.read_translations(p, {"A\nB"}), {"A\nB": "Ç\nŞ"})
            for rows in [[["A\nB", "Ç Ş"]], [["A\nB", ""]], [["A\nB", "Ç\nŞ"], ["A\nB", "Ç\nŞ"]], [["other", "metin"]], [["A\nB", "Ç\0\nŞ"]]]:
                write(rows)
                with self.assertRaises(ValueError):
                    mod.read_translations(p, {"A\nB"})


if __name__ == "__main__":
    unittest.main()
