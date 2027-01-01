"""RTAE41 source-native marker/verifier regression checks. No game files written."""
import csv,copy,struct,unittest
from pathlib import Path
import font_marker_check as f
from yama_uret import tr_enc
class MarkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (f.ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as src:
            cls.rows=list(csv.DictReader(src))
        cls.src=(f.SOURCE/'ini/english.ccd').read_bytes()
        cls.patch=f.ROOT/'yama/riivolution/RTAE41/files/data/textures/fonts'
    def test_original_marker_proof(self):
        self.assertEqual(f.verify_markers(self.rows,self.src,report=False),f.CODES)
    def test_new_marker_fails(self):
        rows=copy.deepcopy(self.rows)
        row=next(r for r in rows if not f.marker_positions(r['EN']))
        row['TR']+='|'
        with self.assertRaises(AssertionError):f.verify_markers(rows,self.src,report=False)
    def test_moved_pipe_fails(self):
        rows=copy.deepcopy(self.rows);row=next(r for r in rows if '|' in r['TR'])
        p=row['TR'].index('|')
        row['TR']=row['TR'][:p]+row['TR'][p+1:p+2]+'|'+row['TR'][p+2:]
        with self.assertRaises(AssertionError):f.verify_markers(rows,self.src,report=False)
    def test_unverified_literal_change_fails(self):
        rows=copy.deepcopy(self.rows);row=next(r for r in rows if r['ID']=='10119');row['TR']='[2]'
        with self.assertRaises(AssertionError):f.verify_markers(rows,self.src,report=False)
    def test_new_visual_missing_not_exempted(self):
        e=f.verify_markers(self.rows,self.src,report=False)
        codes=f.source_off((self.patch/(f.TANGO[0]+'.off')).read_bytes())
        self.assertNotIn(0x80,codes)
        self.assertIn(0x80,f.missing_visual_bytes([{'TR':'€'}],tr_enc,codes,e))
    def font(self,name):
        return [(p/(name+ext)).read_bytes()for ext in ('.tpl','.off')for p in (f.SOURCE/'textures/fonts',self.patch)]
    def test_existing_native_aliases_preserved(self):
        name=f.TANGO[0];sb,db,so,do=self.font(name)
        f.verify_native_font(name,sb,db,so,do)
        self.assertEqual(f.source_off_rows(so).count(f.source_off_rows(so)[0]),1)
        self.assertEqual(sum(c==0x2d for c,r in f.source_off_rows(so)),2)
        self.assertEqual(sum(c==0x23 for c,r in f.source_off_rows(so)),2)
    def test_alias_change_fails(self):
        name=f.TANGO[0];sb,db,so,do=self.font(name);changed=bytearray(do)
        n=struct.unpack_from('<I',so)[0]
        p=12+n*17;changed[p+1:p+17]=changed[13:29] # new code reuses existing rect
        with self.assertRaises(AssertionError):f.verify_native_font(name,sb,db,so,bytes(changed))
    def test_original_atlas_damage_fails(self):
        name=f.TANGO[0];sb,db,so,do=self.font(name);changed=bytearray(db);changed[64]^=1
        with self.assertRaises(AssertionError):f.verify_native_font(name,sb,bytes(changed),so,do)
    def test_turkish_glyph_damage_fails(self):
        name=f.TANGO[1];sb,db,so,do=self.font(name);changed=bytearray(db)
        off=f.cell_offsets(db,f.source_off(do)[0x81])[0];changed[off]^=1
        with self.assertRaises(AssertionError):f.verify_native_font(name,sb,bytes(changed),so,do)
if __name__=='__main__':unittest.main()

