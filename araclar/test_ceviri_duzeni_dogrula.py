import tempfile
import unittest
from pathlib import Path
from ceviri_duzeni_dogrula import check


class CanonicalTableTests(unittest.TestCase):
    def test_only_artificial_canonical_shards_are_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "Example [AAAA01]"
            for relative in ("ceviri/metin.csv", "ceviri/metin_0400.csv", "ceviri/msbt/mg100ms.csv", "ceviri/parcalar/story_0000.csv", "varliklar/metin_0000.csv"):
                path = project / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("EN,TR\n", encoding="utf8")
            games, found = check(root)
            self.assertEqual(games, 1)
            self.assertEqual({x.relative_to(project.name).as_posix() for x in found}, {"ceviri/metin_0400.csv", "ceviri/parcalar/story_0000.csv"})


if __name__ == "__main__":
    unittest.main()
