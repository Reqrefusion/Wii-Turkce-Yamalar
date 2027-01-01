import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stderr,redirect_stdout
from io import StringIO
import csv_checkout_dogrula as checkout
import riivolution_dogrula as verify
import riivolution_paketle as pack

class BatchTests(unittest.TestCase):
    def test_unknown_selection(self):
        with patch('sys.argv',['tool','--game','ZZZZZZ']),redirect_stdout(StringIO()),patch.object(checkout,'git',return_value=b'Game [ABC123]/ceviri/x.csv\0'),patch.object(verify,'yayin_dosyalari',return_value={}):
            self.assertTrue(checkout.main())
            self.assertTrue(verify.main())

    def test_partial_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'ABC123').mkdir()
            (root/'ABC123/file').write_bytes(b'x')
            xml=root/'ABC123.xml'
            xml.write_text('<wiidisc><id game="ABC1"/><patch><file external="ABC123/file" offset="4"/></patch></wiidisc>')
            with self.assertRaises(ValueError):
                pack.filtered(xml,0)

    def test_conflict_before_first_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for game in ['ABC123','XYZ123']:
                xml=root/game/'yama/riivolution'/(game+'.xml')
                xml.parent.mkdir(parents=True)
                xml.write_text('<wiidisc><id game="'+game[:4]+'"/></wiidisc>')
            (root/'XYZ123.zip').touch()
            with patch.object(pack,'ROOT',root),patch.object(pack.json,'loads',return_value={'ABC123':0,'XYZ123':0}),patch('sys.argv',['tool',tmp]),redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit):
                    pack.main()
            self.assertFalse((root/'ABC123.zip').exists())
