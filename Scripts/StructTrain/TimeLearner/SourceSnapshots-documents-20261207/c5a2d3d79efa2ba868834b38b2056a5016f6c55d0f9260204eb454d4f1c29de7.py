"""The actual 20kHz baseline exceeds the old 16MiB per-observation reader cap."""
import hashlib
import os
from pathlib import Path
import unittest

from ..native_evidence import EvidenceError, load
from ..physical_threshold_proposal import propose_physical_same_matrix_threshold


class PhysicalThresholdLargeRecordedTest(unittest.TestCase):
    def test_complete_actual_twenty_khz_baseline_and_explicit_byte_limit(self):
        native = Path(os.environ['TIMELEARNER_LARGE_THRESHOLD_BASELINE']).resolve(strict=True)
        job, model = load(native/'job.json'), load(native/'model.json')
        self.assertEqual(model['configuration']['model']['frequency_hz'], 20000)
        self.assertEqual(len(job['trials']), 8)
        paths = [native/'execution.json', *(native/f'trial-{i}.json' for i in range(8))]
        self.assertTrue(all(p.stat().st_size > 16*1024**2 for p in paths[1:]))
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        with self.assertRaises(EvidenceError):
            propose_physical_same_matrix_threshold(native, job, model,
                                                  maximum_observation_bytes=16*1024**2)
        proposal = propose_physical_same_matrix_threshold(native, job, model)
        self.assertEqual(len(proposal['rows']), 8)
        self.assertTrue(all(r['samples'] >= 40000 for r in proposal['rows']))
        self.assertTrue(proposal['all_baseline_primary_bytes_verified'])
        self.assertTrue(proposal['actual_native_confirmation_required'])
        self.assertFalse(proposal['classification_assessed'])
        self.assertEqual(proposal['maximum_observation_bytes'], 64*1024**2)
        self.assertEqual(before, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
        output = Path(os.environ['TIMELEARNER_LARGE_THRESHOLD_PROPOSAL_OUTPUT'])
        import json
        with output.open('x', encoding='utf-8') as stream:
            json.dump(proposal, stream, indent=2, allow_nan=False)
            stream.write('\n')
