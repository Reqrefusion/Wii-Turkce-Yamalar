"""Malformed dialogue rows must fail before any existing patch is written."""
import csv,sys,tempfile,unittest
from pathlib import Path
import yama_uret as m
class DialogueTests(unittest.TestCase):
    def test_bad_rows(self):
        for modified in (("9","{{P0}}test"),("0","test"),("0","")):
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory);source=root/"source";translations=root/"translations"
                source.mkdir();translations.mkdir()
                for i in range(7):
                    filename=f"ev_{i}.en.csv"
                    for folder,row in ((source,("0","{{P0}}text")),(translations,modified if i==0 else ("0","{{P0}}test"))):
                        with (folder/filename).open("w",encoding="utf-8",newline="") as f:csv.writer(f).writerow(row)
                with self.assertRaises(ValueError):m.checked_payloads(source,translations)
if __name__=="__main__":unittest.main()
