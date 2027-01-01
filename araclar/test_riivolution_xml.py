import unittest
from riivolution_xml import disc_yolu
class DiskPathTests(unittest.TestCase):
    def test_extraction_wrapper(self):
        env={"/foo/bar":"/Foo/Bar","main.dol":"main.dol"}
        self.assertEqual(disc_yolu("files/foo/bar",env),"/Foo/Bar")
        self.assertEqual(disc_yolu("sys/main.dol",env),"main.dol")
        with self.assertRaises(ValueError):disc_yolu("files/unknown",env)
    def test_nested_and_unique_suffix(self):
        env={"/localize/eu/font.arc":"/Localize/EU/Font.arc","/font/x":"/Font/x"}
        self.assertEqual(disc_yolu("files/EU/Font.arc",env),"/Localize/EU/Font.arc")
        self.assertEqual(disc_yolu("files/DATA/files/Font/x",env),"/Font/x")
        with self.assertRaises(ValueError):disc_yolu("files/EU/Font.arc",{
            **env,"/other/eu/font.arc":"/Other/EU/Font.arc"})
if __name__=="__main__":unittest.main()
