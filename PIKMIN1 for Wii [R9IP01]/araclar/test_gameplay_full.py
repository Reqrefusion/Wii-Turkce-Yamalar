from pathlib import Path
import csv,io,unittest
from gameplay_full import checked_rows,G

class PanelTests(unittest.TestCase):
    def test_invalid_inputs(self):
        with (G/'ceviri/gameplay_blo.csv').open(encoding='utf-8-sig',newline='') as fp:
            rows=list(csv.DictReader(fp))
        def check(data):
            s=io.StringIO()
            writer=csv.DictWriter(s,fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(data)
            s.seek(0)
            with self.assertRaises(ValueError):
                list(checked_rows(s))
        check(rows[:-1])
        check([rows[0],*rows])
        for field,value in [('refs',rows[0]['refs']+'|'+rows[0]['refs']),('EN','wrong'),('TR','bad\x00'),('TR','bad@')]:
            check([{**rows[0],field:value},*rows[1:]])
        check([{**r,'TR':r['TR'].replace('[1 gün]','[1 gün')} for r in rows])

if __name__=='__main__':
    unittest.main()
