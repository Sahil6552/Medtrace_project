"""Run with python -m unittest discover -s tests -v from the project root."""
import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from extraction import parse_pages
from documents import tesseract_path, LIMIT

ROOT=Path(__file__).resolve().parents[1]
HEAD={'X-MedTrace':'local'}
DATA={'rows':[{'name':'Example A','strength':'','frequency':'','duration':'','reviewed':True}],
      'tests':'Example panel','date':None,'sample':True}

class Workspace(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.old=app.DB
        app.DB=Path(tmp.name)/'test.sqlite'
        self.addCleanup(setattr,app,'DB',self.old)
        self.client=TestClient(app.app,headers=HEAD)
        self.addCleanup(self.client.close)
        self.assertEqual(self.client.get('/').status_code,200)

    def test_pdf_sample(self):
        res=self.client.get('/api/example/sample')
        self.assertEqual(res.status_code,200)
        d=res.json()
        self.assertEqual(d['rows'][0]['frequency'].lower(),'once daily')
        self.assertEqual(d['rows'][1]['strength'],'20 mg')
        self.assertEqual(d['tests'],'Example panel')
        self.assertEqual(d['date'],'2026-12-12')
        self.assertTrue(d['images'][0].startswith('data:image/png;base64,'))
        self.assertEqual(self.client.get('/api/history').json()['items'],[])

    def test_upload_pdf(self):
        data=(ROOT/'examples/sample.pdf').read_bytes()
        d=self.client.post('/api/scan',files={'file':('f.pdf',data)}).json()
        self.assertEqual(d['method'],'PDF text')
        self.assertEqual([r['name'] for r in d['rows']],['Example Alpha','Example Beta'])

    @unittest.skipUnless(tesseract_path(),'Optional Tesseract not installed')
    def test_real_ocr(self):
        data=(ROOT/'examples/printed.png').read_bytes()
        d=self.client.post('/api/scan',files={'file':('f.png',data)}).json()
        self.assertEqual(d['method'],'Tesseract OCR')
        self.assertTrue(any(r['name']=='Example Alpha' for r in d['rows']))

    def test_image_without_engine(self):
        with patch('documents.tesseract_path',return_value=None):
            data=(ROOT/'examples/printed.png').read_bytes()
            r=self.client.post('/api/scan',files={'file':('f.png',data)})
            self.assertEqual(r.status_code,422)
            self.assertIn('Tesseract',r.json()['detail'])

    def test_missing_field(self):
        d=self.client.get('/api/example/review').json()
        self.assertEqual(d['rows'][1]['strength'],'')
        self.assertTrue(d['rows'][1]['flags'])

    def test_ambiguous_date_and_strength(self):
        d=parse_pages(['Date: 04/05/2026\nExample A 1 mg or 2 mg once daily 5 days'])
        self.assertEqual(d['date'],'')
        self.assertEqual(d['rows'][0]['strength'],'')
        self.assertTrue(d['rows'][0]['flags'])

    def test_literal_wording(self):
        for phrase in ['every other day','morning and night']:
            result=parse_pages(['Demo Wave 5 mg '+phrase+' 10 days'])
            self.assertEqual(result['rows'][0]['frequency'],phrase)

    def test_unrecognized_text(self):
        d=self.client.post('/api/text',json={'text':'Fictional record only'}).json()
        self.assertEqual(d['rows'],[])

    def test_page_references(self):
        d=parse_pages(['Date: 2026-02-30','Header\nExample Alpha 10 mg once daily 2 days'])
        source=d['lines'][d['rows'][0]['ref']]
        self.assertEqual((source['page'],source['line']),(2,2))
        self.assertFalse(d['date'])

    def test_empty_or_invalid_upload(self):
        for data in [b'',b'not an image',b'%PDF-invalid']:
            r=self.client.post('/api/scan',files={'file':('sample.png',data)})
            self.assertEqual(r.status_code,422)
        self.assertEqual(self.client.post('/api/text',json={'text':'   '}).status_code,422)

    def test_too_large(self):
        self.assertEqual(self.client.post('/api/scan',files={'file':('large.png',b'0'*(LIMIT+80000))}).status_code,413)

    def test_no_unreviewed_save(self):
        for bad in [False,'yes',1]:
            body={**DATA,'rows':[{**DATA['rows'][0],'reviewed':bad}]}
            self.assertEqual(self.client.post('/api/history',json=body).status_code,422)

    def test_no_extra_private_text(self):
        self.assertEqual(self.client.post('/api/history',json={**DATA,'raw':'sample'}).status_code,422)

    def test_history_isolation_and_delete(self):
        saved=self.client.post('/api/history',json=DATA)
        self.assertEqual(saved.status_code,201)
        uid=saved.json()['id']
        self.assertEqual(self.client.get('/api/history').json()['items'],[saved.json()])
        with TestClient(app.app,headers=HEAD) as other:
            self.assertEqual(other.get('/api/history').json()['items'],[])
            self.assertEqual(other.delete('/api/history/'+uid).status_code,404)
        self.assertEqual(self.client.delete('/api/history/'+uid).status_code,200)
        self.assertEqual(self.client.get('/api/history').json()['items'],[])

    def test_same_origin_only(self):
        self.assertEqual(self.client.post('/api/history',json=DATA,headers={'Origin':'https://example.invalid'}).status_code,403)
        self.assertEqual(self.client.get('/api/history',headers={'X-MedTrace':''}).status_code,403)
        self.assertEqual(self.client.get('/app.py').status_code,404)
        self.assertEqual(self.client.get('/api/history',headers={'Host':'example.invalid'}).status_code,400)

if __name__=='__main__':
    unittest.main()
