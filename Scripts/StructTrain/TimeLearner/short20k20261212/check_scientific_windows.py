"""Exercise accounting boundaries using the published F/F1 checkpoint in memory."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scientific_windows import reconcile

DOCS = Path(__file__).resolve().parents[4]/'Docs/StructTrain/DendrTimeLearner2'


class Accounting(unittest.TestCase):
    def setUp(self):
        names = ['ResearchCaseLedger', 'ReferenceReceipts', 'ScientificCheckpoint',
                 'ClassicF', 'ClassicF1', 'ClassicFCal', 'ClassicF1Cal']
        self.files = {name: json.loads((DOCS/('Short'+name+'-20261212-a1.json')).read_bytes())
                      for name in names}

    def snapshot(self):
        data = {'Short'+k+'-20261212-a1.json': json.dumps(v).encode() for k,v in self.files.items()}
        with patch.object(Path, 'exists', lambda p: p.name in data), \
             patch.object(Path, 'read_bytes', lambda p: data[p.name]):
            return reconcile(DOCS)

    def test_exact_and_unknown(self):
        snapshot = self.snapshot()
        self.assertEqual(snapshot['totals']['all'], dict(maximum=5146, counted=926,
                         technical_reserve=8, pending_reserve=3316, upper_bound=4250))
        cases = snapshot['cases']
        self.assertIsNone(cases['short20k-historical-classic-rs-c250pf-f2000']['counted'])
        self.assertEqual(cases['short20k-historical-classic-rs-c250pf-f20000']['counted'], 0)
        self.assertEqual(sum(r.get('unconsumed_included',0) for r in cases.values()), 8)

    def test_count_recovered_once(self):
        self.files['ReferenceReceipts']['cases'][0]['physical_windows'] += 25
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_missing_partial(self):
        self.files['ClassicF1']['training_detail']['sequence'].pop()
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_other_model(self):
        self.files['ClassicFCal']['source_revision'] = 'mismatch'
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_unconfirmed_threshold(self):
        self.files['ClassicF1Cal']['Cal_passed'] = True
        with self.assertRaises(ValueError):
            self.snapshot()


if __name__ == '__main__':
    unittest.main()
