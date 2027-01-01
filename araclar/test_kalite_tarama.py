import unittest
import tempfile
from pathlib import Path
from kalite_tarama import kapsam_disi_bos_hedef_mi, dosyayi_tara, ProjeSonucu, JAPONCA_RE, sutunlari_bul, en_iyi_kaynak, satir_denetle

class ScopeTests(unittest.TestCase):
    def test_merged_master_is_scanned(self):
        name = "Need for Speed Carbon [RNSE69]"
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / name
            table = project / "ceviri" / "RNSE69.csv"
            table.parent.mkdir(parents=True)
            table.write_text("FILE,SECTION,ID,HASH,KEY,EN,FR,DE,IT,ES,TR\nmenu,main,1,abcd,key,Start game,,,,,Oyunu başlat\n", encoding="utf-8-sig")
            result = ProjeSonucu(name)
            dosyayi_tara(table, project, result, 3, False)
            self.assertEqual(result.dosya, 1)
            self.assertEqual(result.satir, 1)
            self.assertFalse(result.atlanan)

    def test_only_native_non_english_blank(self):
        p = "BASARA [SB3P08]"
        h = ["id", "entry", "EN", "TR"]
        for lang in ("ger", "fre", "spa", "ita"):
            row = ["1", "/".join(["msg", "drama", lang, "drama"]), "Source", ""]
            self.assertTrue(kapsam_disi_bos_hedef_mi(p, h, row, ""))
            self.assertFalse(kapsam_disi_bos_hedef_mi(p, h, row, "TR"))
        self.assertFalse(kapsam_disi_bos_hedef_mi(p, h, ["2", "msg/drama/eng/drama", "Hello", ""], ""))
        self.assertFalse(kapsam_disi_bos_hedef_mi("Other", h, ["2", "msg/drama/ger/drama", "Hello", ""], ""))

    def test_actual_other_languages_are_sources_not_metadata(self):
        cols = ["ID", "EN", "FR", "DE", "GE", "IT", "ES", "NL", "JP", "JPN", "CHN", "KOR", "EU_English", "US_FRA", "JP_raw_hex", "jp_source_sha256", "DE_box", "EN_SHA", "TR"]
        source, target = sutunlari_bul(cols)
        self.assertEqual(set(source), {"en", "fr", "de", "ge", "it", "es", "nl", "jp", "jpn", "chn", "kor", "eu_english", "us_fra"})
        self.assertEqual(en_iyi_kaynak(source), cols.index("EU_English"))
        self.assertEqual(target, {"tr": cols.index("TR")})

    def test_preserved_native_controls_are_not_corruption(self):
        self.assertNotIn("degisken", satir_denetle(["Hello\x1a there", "Bonjour\x1a ici"], "Merhaba\x1a orada"))
        self.assertIn("degisken", satir_denetle(["Hello\x1a there"], "Merhaba\x1b orada"))
        self.assertIn("degisken", satir_denetle(["Hello"], "Merhaba\ufffd"))

    def test_exact_native_pad_is_not_japanese_dialogue(self):
        self.assertNotIn("japonca", satir_denetle(["Press <PAD=†振縦>"], "<PAD=†振縦> düğmesine bas"))
        self.assertIn("japonca", satir_denetle(["Press <PAD=†振縦>"], "<PAD=†振横> düğmesine bas"))
        self.assertIn("japonca", satir_denetle(["Press <PAD=†振縦>"], "<PAD=†振縦> こんにちは"))

    def test_native_middle_dot_not_japanese_letter(self):
        self.assertFalse(JAPONCA_RE.search("\u30fb"))
        self.assertTrue(JAPONCA_RE.search("\u30ab"))
        self.assertTrue(JAPONCA_RE.search("\u65e5"))

    def test_primary_language(self):
        self.assertIn("token", satir_denetle(["Player &&1", "Joueur"], "Oyuncu"))
        self.assertIn("token", satir_denetle(["%s"], "%S"))
        self.assertIn("degisken", satir_denetle(["\x01Jump", "Saut"], "Zıpla"))
        self.assertNotIn("token", satir_denetle(["&&1 &&2"], "&&2 &&1"))

    def test_broken_text(self):
        for word in ("G?venlik", "??mel", "kay?t", "SA? KAL"):
            self.assertIn("harf", satir_denetle(["Test"], word))
        self.assertNotIn("harf", satir_denetle(["Leave?"], "Çıkılsın mı?"))
        self.assertIn("gorunmez", satir_denetle(["Unlock"], "Kilidi \u200baç"))
        self.assertIn("bitisik", satir_denetle(["%s joined"], "%skatıldı"))
        self.assertIn("mesafe", satir_denetle(["18 miles east"], "29 mil doğuda"))
        self.assertNotIn("mesafe", satir_denetle(["18 miles east"], "29 km doğuda"))

    def test_short_labels_and_missing_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); f=p/"font_menu.csv"
            f.write_text("KEY,FR,EN,TR\n1,Oui,OK,Tamam\n2,Non,No\n3,Vie,HP,%s\n",encoding="utf8")
            r=ProjeSonucu("test")
            dosyayi_tara(f,p,r,1,False)
            self.assertEqual((r.satir,r.sayaclar["sutun"],r.sayaclar["token"]),(2,1,1))
