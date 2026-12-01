"""Budget declarations on the real bound quarter-capacitance cold job.

This suite makes no claim about native training or its convergence.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

from ..model_identity import canonical_model_sha256 as digest
from ..native_evidence import EvidenceError
from ..rs_search_budget import declare_job


def factor():
    return dict(kind='timelearner_resistance_search_budget', schema_version=1,
        maximum_candidates_per_input=32, maximum_probes=320,
        maximum_wall_seconds=61200, maximum_total_primary_bytes=1024**3)


class ResistanceBudgetDeclaration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get('TIMELEARNER_RS_COLD_JOB')
        if not path:
            raise unittest.SkipTest('Bound actual Classic/Rs cold job is required')
        cls.original = json.loads(Path(path).read_bytes())
        if cls.original['sha256'] != '120eae17fed0398da94435db48e9994336ca1c86ee8109c37771348a50ef8fd1':
            raise AssertionError('The declared actual source fixture changed')

    def test_only_declared_operational_fields_change(self):
        source = deepcopy(self.original)
        job = declare_job(source, 'Rs-quarter-budget32/check', factor())
        self.assertEqual(source, self.original)
        expected = deepcopy(self.original)
        c = expected['configuration']; c['run_id'] = 'Rs-quarter-budget32/check'
        c['search']['maximum_candidates_per_input'] = 32
        c['search']['maximum_probes'] = 320; c['maximum_wall_seconds'] = 61200
        c['composite_measurement']['maximum_total_primary_bytes'] = 1024**3
        expected['sha256'] = digest({k:v for k,v in expected.items() if k != 'sha256'})
        self.assertEqual(job, expected)

    def test_physics_targets_tolerances_and_algorithm_policy_are_preserved(self):
        job = declare_job(self.original, 'Rs-quarter-budget32/preserved', factor())
        a = self.original['configuration']; b = job['configuration']
        for key in ('model', 'windows', 'peak_selection', 'minimum_amplitude',
                    'duration', 'maximum_sample_gap', 'maximum_samples', 'maximum_model_seconds',
                    'invalid_measurement_recovery'):
            self.assertEqual(a[key], b[key])
        for key in ('bounds', 'tolerances', 'maximum_sweeps', 'resistance_subdivision_depth'):
            self.assertEqual(a['search'][key], b['search'][key])
        self.assertEqual(a['composite_measurement']['candidate_window_policy'],
                         b['composite_measurement']['candidate_window_policy'])
        self.assertEqual(self.original['optional_modes'], job['optional_modes'])

    def test_insufficient_or_unbounded_budgets_are_refused(self):
        for key,value in [('maximum_candidates_per_input', True),
                ('maximum_candidates_per_input', 8), ('maximum_candidates_per_input', 513),
                ('maximum_probes', 201), ('maximum_probes', 512),
                ('maximum_wall_seconds', 32400-1), ('maximum_wall_seconds', 72001),
                ('maximum_wall_seconds', float('nan')),
                ('maximum_total_primary_bytes', 512*1024**2-1),
                ('maximum_total_primary_bytes', 1024**3+1)]:
            with self.subTest(key=key,value=value), self.assertRaises(EvidenceError):
                f = factor(); f[key] = value
                declare_job(self.original, 'Rs-quarter-budget32/refused', f)
        with self.assertRaises(EvidenceError):
            declare_job(self.original, 'Rs-quarter-budget32/refused', {**factor(), 'tolerance': .01})

    def test_other_learning_family_cannot_enter_as_same_control(self):
        # Rehash each otherwise real declaration: rejection must depend on its
        # semantics, rather than only on a stale outer checksum.
        for field,value in [('normalization','N0'), ('branch',True)]:
            source = deepcopy(self.original); source['configuration']['model'][field] = value
            source['sha256'] = digest({k:v for k,v in source.items() if k != 'sha256'})
            with self.subTest(field=field), self.assertRaises(EvidenceError):
                declare_job(source, 'Rs-quarter-budget32/wrong-family', factor())
