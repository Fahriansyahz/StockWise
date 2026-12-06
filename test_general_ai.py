import unittest
import io
import json
from unittest.mock import patch
from engine import analyze, EXAMPLE_DATA
from general_ai import respond, route, general_context, reserve_call, _calls

class HybridTests(unittest.TestCase):
    def setUp(self):
        self.result=analyze(EXAMPLE_DATA)
        _calls.clear()
    def test_local_never_calls_api(self):
        with patch('general_ai.urlopen') as api:
            reply=respond('Kenapa stok saya kritis?',self.result,api_key='test')
            self.assertEqual(reply['source'],'stock'); self.assertIn('13 hari',reply['content']); api.assert_not_called()
    def test_routing(self):
        self.assertEqual(route('Apa itu machine learning?'),'general')
        self.assertEqual(route('Apa status stok?'),'stock')
        self.assertEqual(route('Apa itu algoritma?'),'general')
        self.assertEqual(route('Apa itu gudang data?','Umum'),'general')
        self.assertEqual(route('Apa itu teknik industri?','Persediaan'),'stock')
    def test_no_key(self):
        with patch('general_ai.urlopen') as api:
            r=respond('Apa itu machine learning?',self.result)
            self.assertFalse(r['ok']); self.assertIn('belum diaktifkan',r['content']); api.assert_not_called()
    def test_api_mock(self):
        history=[{'role':'assistant','content':'stok rahasia 120 ton','source':'stock'},{'role':'user','content':'Halo AI','source':'general'}]
        obj={'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':'Jawaban umum'}]}]}
        with patch('general_ai.urlopen',return_value=io.BytesIO(json.dumps(obj).encode())) as api:
            r=respond('Jelaskan teknik industri',self.result,history=history,api_key='mock-key')
            self.assertEqual(r['content'],'Jawaban umum'); self.assertTrue(r['ok'])
            payload=json.loads(api.call_args.args[0].data)
            self.assertFalse(payload['store']); self.assertNotIn('stok rahasia',str(payload)); self.assertIn('Halo AI',str(payload))
    def test_rate_limit(self):
        self.assertTrue(all(reserve_call(100) for _ in range(4)))
        self.assertFalse(reserve_call(101)); self.assertTrue(reserve_call(161))
    def test_api_failure(self):
        from urllib.error import HTTPError
        with patch('general_ai.urlopen',side_effect=HTTPError('url',429,'rate',None,None)):
            r=respond('Jelaskan teknik industri',api_key='mock-key')
            self.assertFalse(r['ok']); self.assertIn('kuota',r['content'])
    def test_general_before_analysis(self):
        self.assertEqual(respond('Apa itu teknik industri?')['source'],'general')
        self.assertIn('Belum ada hasil analisis',respond('Kenapa stok saya kritis?')['content'])
