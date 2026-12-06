import unittest
from assistant import answer, SUGGESTIONS
from engine import analyze, EXAMPLE_DATA

class AssistantTests(unittest.TestCase):
    def setUp(self): self.r=analyze(EXAMPLE_DATA)
    def test_context(self):
        self.assertIn('Stok kritis',answer(SUGGESTIONS[0],self.r))
        self.assertIn('13 hari',answer(SUGGESTIONS[0],self.r))
        self.assertIn('8 hari',answer(SUGGESTIONS[2],self.r))
        self.assertIn('315 ton',answer(SUGGESTIONS[3],self.r))
        self.assertIn('Pemasok alternatif',answer(SUGGESTIONS[1],self.r))
    def test_changed_context(self):
        r=analyze(dict(EXAMPLE_DATA,current_stock=400,main_supplier_available=True))
        self.assertIn('Stok aman menurut model',answer(SUGGESTIONS[0],r))
        self.assertNotIn('13 hari',answer(SUGGESTIONS[2],r))
        self.assertIn('tidak aktif',answer('Apa aturan R07?',r))
    def test_why_and_no_data(self):
        self.assertIn('Belum ada',answer('Apa status saya?'))
        self.assertIn('Membandingkan',answer('Mengapa lead time diperlukan?'))
    def test_trace_and_limits(self):
        self.assertIn('R07',answer('Aturan apa yang aktif?',self.r))
        self.assertIn('belum menghitung',answer('Berapa jumlah optimal?',self.r))
        self.assertIn('belum mengenali',answer('Siapa presiden?',self.r))
    def test_supplier_warehouse(self):
        self.assertIn('tidak tersedia',answer('Bagaimana pemasok?',self.r))
        self.assertIn('90%',answer('Bagaimana gudang?',self.r))
    def test_no_mutation(self):
        import copy
        original=copy.deepcopy(self.r)
        for q in SUGGESTIONS: answer(q,self.r)
        self.assertEqual(original,self.r)
