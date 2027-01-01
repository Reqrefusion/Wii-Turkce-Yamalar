import unittest
from yama_uret import csv_indeksle, TOK

A="⟦MSBT:0E0000000300020001⟧"
B="⟦MSBT:0E000000030002FFFF⟧"

class ValidationTests(unittest.TestCase):
    def row(self,en,tr):
        return {"ARC":"a.arc","MSBT":"a.msbt","IDX":"0","EN":en,"TR":tr}
    def test_order_matters_even_when_multiset_matches(self):
        with self.assertRaises(ValueError):
            csv_indeksle([self.row(A+"one"+B,B+"bir"+A)])
    def test_duplicate_rows_rejected(self):
        r=self.row(A+"one"+B,A+"bir"+B)
        with self.assertRaises(ValueError):
            csv_indeksle([r,r])
    def test_valid_control_spans_and_literal_newline(self):
        self.assertEqual(csv_indeksle([self.row(A+"one\\n"+B,A+"bir\\n"+B)])[("a.arc","a.msbt")][0],
                         (A+"one\\n"+B,A+"bir\\n"+B))
if __name__=="__main__":
    unittest.main()
