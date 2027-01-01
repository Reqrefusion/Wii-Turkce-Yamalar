"""Barrel Blast gerçek metin kontrol kodları ve dize kuyrukları regresyonu."""
import csv
import struct
import unittest
from pathlib import Path
import yama_uret as y


def make_file(chunks, prefix=()):
    pool = list(prefix)
    offsets = []
    for chunk in chunks:
        offsets.append(len(pool))
        pool.extend(chunk)
    return (struct.pack(">I", len(chunks))
            + struct.pack(">%dI" % len(chunks), *offsets)
            + struct.pack(">%dH" % len(pool), *pool))


class TextRegression(unittest.TestCase):
    def test_zero_parameters_and_printable_parameter(self):
        control = [0xFFFF, 0x001E, 0, 3, 3, 0xFFFF, 0x0007, 0x005C,
                   0xFFFF, 0x0011, 0]
        old = [ord("A"), *control, ord("B")]
        tail = [0, ord("#"), 0x3042, 0]
        b = make_file([old + tail, [ord("C"), 0]], prefix=(7, 8))
        _, _, _, ss = y.parse_file(b)
        self.assertEqual(ss[0], old)
        en = y.disp(old)
        self.assertEqual(en, "A⟦FFFF001E000000030003⟧⟦FFFF0007005C⟧⟦FFFF00110000⟧B")
        self.assertEqual(y.undisp(en), old)
        tr = en.replace("A", "Ş").replace("B", "ç")
        out = y.pack_text_file(b, {en: tr})
        _, offsets, pool, ss2 = y.parse_file(out)
        self.assertEqual(ss2[0], y.undisp(tr))
        self.assertEqual(pool[:offsets[0]], [7, 8])
        self.assertEqual(pool[offsets[0] + len(ss2[0]):offsets[1]], tail)
        self.assertEqual(ss2[1], [ord("C")])
        with self.assertRaises(ValueError):
            y.pack_text_file(b, {en: tr.replace("⟦FFFF00110000⟧", "")})

    def test_real_source_and_patch(self):
        if not y.KAYNAK.is_dir():
            self.skipTest("Yerel orijinal arşiv çıkarılmamış")
        with y.CSV.open(encoding="utf-8-sig", newline="") as fp:
            mapping = {r["EN"]: y.tr_temiz(r["TR"]) for r in csv.DictReader(fp)}
        sources = sorted(y.KAYNAK.glob("*.bin"))
        self.assertEqual(len(sources), 70)
        outdir = y.FILES / "data" / "text"
        checked = 0
        for src in sources:
            with self.subTest(file=src.name):
                raw = src.read_bytes()
                output = (outdir / src.name).read_bytes()
                if src.name in y.DEBUG_FILES:
                    self.assertEqual(output, raw)
                    continue
                c, o, blob, strings = y.parse_file(raw)
                cc, oo, newblob, newstrings = y.parse_file(output)
                self.assertEqual(c, cc)
                self.assertEqual(blob[:o[0]], newblob[:oo[0]])
                for i, (a, b) in enumerate(zip(strings, newstrings)):
                    key = y.disp(a)
                    self.assertIn(key, mapping)
                    self.assertEqual(b, y.undisp(mapping[key]))
                    lim = o[i + 1] if i + 1 < c else len(blob)
                    nlim = oo[i + 1] if i + 1 < cc else len(newblob)
                    self.assertEqual(blob[o[i] + len(a):lim],
                                     newblob[oo[i] + len(b):nlim])
                    checked += 1
                self.assertEqual(y.pack_text_file(raw, mapping), output)
        self.assertEqual(checked, 440)


if __name__ == "__main__":
    unittest.main()
