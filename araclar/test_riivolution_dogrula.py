import unittest
from riivolution_dogrula import oyun_kimligi, oyun_klasoru_mu


class OyunKimligiTests(unittest.TestCase):
    def test_ayni_oyunun_ek_klasorleri_kabul_edilir(self):
        self.assertTrue(oyun_klasoru_mu("SOUP01_moc5/1-0000.part", "SOUP01"))
        self.assertTrue(oyun_klasoru_mu("/SOUP01/files/a.arc", "SOUP01"))
        self.assertFalse(oyun_klasoru_mu("RZDP01/files/a.arc", "SOUP01"))
        self.assertFalse(oyun_klasoru_mu("SOUP01", "SOUP01"))

    def test_ek_xml_ana_oyunun_kimligini_kullanir(self):
        self.assertEqual(oyun_kimligi("SOUP01_sistem"), "SOUP01")
        self.assertEqual(oyun_kimligi("RZDP01"), "RZDP01")


if __name__ == "__main__":
    unittest.main()
