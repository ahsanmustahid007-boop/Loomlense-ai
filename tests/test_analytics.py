import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
import pandas as pd
from fastapi.testclient import TestClient

from api.main import app


class FactoryDemo(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict('os.environ', {'SQLITE_PATH': str(Path(self.temp.name) / 'test.db'), 'DATABASE_URL': '', 'LLM_API_KEY': ''})
        self.env.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.env.stop()
        self.temp.cleanup()

    def test_seed_and_filter(self):
        data = self.client.get('/api/analytics').json()
        self.assertEqual(data['totals']['units'], 319926)
        self.assertEqual(len(data['alerts']), 3)
        self.assertEqual(len(data['consumptionAlerts']), 1)
        line = self.client.get('/api/analytics', params={'line': 'Line 02', 'end': '2026-10-10'}).json()
        self.assertEqual(line['records'], 10)
        self.assertEqual(line['alerts'], [])

    def test_import_roundtrip(self):
        csv = self.client.get('/api/sample.csv').content
        book = io.BytesIO()
        pd.read_csv(io.BytesIO(csv)).to_excel(book, index=False)
        for name, content in [('example.csv', csv), ('example.xlsx', book.getvalue())]:
            result = self.client.post('/api/import', params={'filename':name}, content=content)
            self.assertEqual(result.status_code, 200)
            data = self.client.get('/api/analytics', headers={'X-Dataset':result.json()['token']}).json()
            self.assertEqual(data['totals']['units'], 319926)
            self.assertFalse(data['demo'])
        self.assertEqual(self.client.post('/api/import?filename=invalid.csv', content=b'wrong\n1').status_code, 422)
        self.assertEqual(self.client.get('/api/analytics', headers={'X-Dataset':'missing'}).status_code, 404)

    def test_offline_answer(self):
        answer = self.client.post('/api/copilot', json={'question':'Which spike should I inspect?'}).json()
        self.assertEqual(answer['mode'], 'Offline analyst')
        self.assertIn('26,750', answer['answer'])


if __name__ == '__main__':
    unittest.main()

