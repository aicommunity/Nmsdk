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


class ResistanceFrequencyDeclaration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ResistanceBudgetDeclaration.setUpClass()
        cls.original = ResistanceBudgetDeclaration.original

    def test_clock_change_preserves_physics_goals_and_search_budgets(self):
        from ..frequency_comparison import retime_declared_cold_job
        source = declare_job(self.original, 'Rs-quarter-20k/check', factor())
        changed, report = retime_declared_cold_job(source, 20000, 'Rs-quarter-20k/check')
        before, after = deepcopy(source['configuration']['model']), deepcopy(changed['configuration']['model'])
        self.assertEqual(before.pop('frequency_hz'), 2000)
        self.assertEqual(after.pop('frequency_hz'), 20000)
        self.assertEqual(before, after)
        for key in ('search', 'windows', 'minimum_amplitude', 'peak_selection', 'duration'):
            self.assertEqual(source['configuration'][key], changed['configuration'][key])
        self.assertEqual(source['profile_archives'], changed['profile_archives'])
        self.assertEqual(source['optional_modes'], changed['optional_modes'])
        self.assertTrue(report['graph_feature_term_budget_unchanged'])
        self.assertTrue(report['native_effective_frequency_readback_still_required'])

    def test_roundtrip_restores_the_entire_actual_job(self):
        from ..frequency_comparison import retime_declared_cold_job
        source = declare_job(self.original, 'Rs-quarter-20k/roundtrip', factor())
        high, _ = retime_declared_cold_job(source, 20000, source['configuration']['run_id'])
        restored, _ = retime_declared_cold_job(high, 2000, source['configuration']['run_id'])
        self.assertEqual(restored, source)
        self.assertEqual(high['configuration']['composite_measurement']['maximum_total_primary_bytes'],
                         10*source['configuration']['composite_measurement']['maximum_total_primary_bytes'])

    def test_unknown_clocks_and_inconsistent_sampling_contract_are_refused(self):
        from ..frequency_comparison import retime_declared_cold_job
        source = declare_job(self.original, 'Rs-quarter-20k/refused', factor())
        for frequency in (True, 1999, 4000, 20000.0):
            with self.subTest(frequency=frequency), self.assertRaises((AssertionError, EvidenceError)):
                retime_declared_cold_job(source, frequency, source['configuration']['run_id'])
        damaged = deepcopy(source)
        damaged['configuration']['maximum_sample_gap'] *= 2
        damaged['sha256'] = digest({k:v for k,v in damaged.items() if k != 'sha256'})
        with self.assertRaises((AssertionError, EvidenceError)):
            retime_declared_cold_job(damaged, 20000, source['configuration']['run_id'])


class ResistanceGroupWallBudgetDeclaration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ResistanceBudgetDeclaration.setUpClass()
        cls.original = ResistanceBudgetDeclaration.original

    def test_only_the_explicit_group_wall_allowance_changes_at_the_same_clock(self):
        from ..frequency_comparison import retime_declared_cold_job
        f = dict(factor(), schema_version=2, maximum_group_wall_seconds=18000)
        old = declare_job(self.original, 'Rs-quarter-20k/group-wall', factor())
        new = declare_job(self.original, 'Rs-quarter-20k/group-wall', f)
        old, _ = retime_declared_cold_job(old, 20000, old['configuration']['run_id'])
        new, _ = retime_declared_cold_job(new, 20000, new['configuration']['run_id'])
        self.assertEqual(old['configuration']['composite_measurement']['maximum_group_wall_seconds'], 1800)
        expected = deepcopy(old)
        expected['configuration']['composite_measurement']['maximum_group_wall_seconds'] = 18000
        expected['sha256'] = digest({k:v for k,v in expected.items() if k != 'sha256'})
        self.assertEqual(new, expected)

    def test_noop_shorter_unbounded_or_global_budget_exceeding_group_is_rejected(self):
        for value in (True, 0, 1800, 1799, 61201, float('inf'), float('nan')):
            with self.subTest(value=value), self.assertRaises(EvidenceError):
                declare_job(self.original, 'Rs-quarter-20k/group-invalid',
                    dict(factor(), schema_version=2, maximum_group_wall_seconds=value))

    def test_legacy_schema_cannot_silently_change_group_time(self):
        with self.assertRaises(EvidenceError):
            declare_job(self.original, 'Rs-quarter-20k/legacy-invalid',
                dict(factor(), maximum_group_wall_seconds=18000))
