"""Production declaration regressions; real graph acceptance runs on workers."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from ..inhibition_modes import declare_job, unwired_control_job, scientific_matrix
from ..native_evidence import EvidenceError
from ..model_identity import canonical_model_sha256 as digest
from ..native_pipeline_worker import validate_job
from .test_candidate_window_training_job import cold7, job


def factor(mode='both', branch=False, delta=8, alpha=1.):
    segment = mode in ('segment_ei', 'both')
    next_on = mode in ('next_segment', 'both') and not (segment and delta == 1)
    return dict(kind='timelearner_structural_inhibition_factor', schema_version=1, mode=mode,
        branch_next_resistance=7. if branch and next_on else None,
        segment_delta=delta if segment else None, segment_alpha=alpha if segment else None)


class InhibitionModeDeclarationTest(unittest.TestCase):
    def test_scientific_condition_uses_production_codec_without_attempt_identity(self):
        from ..linux_inhibition_scientific import condition_record
        root = Path(__file__).resolve().parents[1]/'specs/structural-inhibition-m4'
        source = json.loads((root/'Classic-Gen-Rs-source.json').read_bytes())
        initial = dict(identity=dict(sha256='a'*64))
        runtime = dict(source_closure=dict(root=dict(head='b'*40, status='')))
        limits = dict(native_memory_bytes=8*1024**3, native_wall_seconds=36000)
        left = condition_record(source, initial, runtime, limits)
        moved = deepcopy(source);moved['configuration']['run_id'] = 'another-attempt'
        moved['configuration']['sample_id'] = 'another-label'
        self.assertEqual(left, condition_record(moved, initial, runtime, limits))
        moved['configuration']['search']['tolerances']['sync'] = .01
        self.assertNotEqual(left['fingerprint'], condition_record(moved, initial, runtime, limits)['fingerprint'])

    def test_scientific_population_and_signed_jobs_match_the_frozen_declaration(self):
        root = Path(__file__).resolve().parents[1]/'specs/structural-inhibition-m4'
        plan = json.loads((root/'matrix.json').read_bytes())
        sources = {k:json.loads((root/v).read_bytes()) for k,v in plan['source_files'].items()}
        jobs, report = scientific_matrix(sources, plan['run_prefix'])
        self.assertEqual(len(jobs), 20)
        self.assertEqual(list(jobs), plan['expected_case_ids'])
        self.assertEqual({k:v['sha256'] for k,v in jobs.items()}, plan['case_job_sha256'])
        self.assertFalse(report['native_Train_started'])
        self.assertFalse(report['whole_scientific_matrix_complete'])

    def test_all_declared_modes_preserve_training_math_and_source(self):
        for branch in (False, True):
            for normalization in ('N0', 'N1'):
                original = job(cold7(branch=branch, n=4))
                original['configuration']['model']['normalization'] = normalization
                original['sha256'] = digest({k:v for k,v in original.items() if k != 'sha256'})
                before = deepcopy(original)
                for mode in ('off', 'next_segment', 'segment_ei', 'both'):
                    declared, report = declare_job(original, 'new-condition', factor(mode, branch))
                    self.assertEqual(original, before)
                    expected = deepcopy(before['configuration']); actual = deepcopy(declared['configuration'])
                    expected.pop('model');actual.pop('model');expected.pop('run_id');actual.pop('run_id')
                    self.assertEqual(expected, actual)
                    self.assertTrue(report['search_bounds_unchanged'])
                    self.assertFalse(report['actual_graph_verified'])
                    self.assertTrue(validate_job('preflight', declared)['native_configuration_validation_required'])

    def test_per_rule_ownership_is_topology_specific_for_heterogeneous_inputs(self):
        for branch in (False, True):
            original = job(cold7(branch=branch, n=4))
            for i, point in enumerate(original['configuration']['model']['inputs']):
                point['resistance'] = float(i+1)
            original['sha256'] = digest({k:v for k,v in original.items() if k != 'sha256'})
            declared, _ = declare_job(original, 'ownership', factor(branch=branch, alpha=2.))
            rules = declared['configuration']['model']['inhibition']
            for i in range(4):
                first, second = rules[2*i:2*i+2]
                self.assertEqual(first['resistance'], 7. if branch else float(i+1))
                self.assertEqual(first['resistance_policy'], 'fixed' if branch else 'follow_input_ratio')
                self.assertEqual(first['input_resistance_ratio'], None if branch else 1.)
                self.assertEqual(second['resistance'], (i+1)/2.)
                self.assertEqual(second['input_resistance_ratio'], .5)

    def test_delta1_priority_cannot_hide_a_dead_next_resistance_factor(self):
        original = job(cold7(branch=True, n=4))
        declared, report = declare_job(original, 'priority', factor(branch=True, delta=1))
        self.assertTrue(report['next_segment_suppressed_by_segment_priority'])
        self.assertEqual(len(declared['configuration']['model']['inhibition']), 4)
        bad = factor(branch=True, delta=1);bad['branch_next_resistance'] = 7.
        with self.assertRaisesRegex(EvidenceError, 'inert_branch_next'):
            declare_job(original, 'dead-factor', bad)

    def test_off_preserves_model_bytes_and_unwired_control_preserves_cable(self):
        original = job(cold7(branch=True, n=4))
        off, _ = declare_job(original, 'off', factor('off', True))
        self.assertEqual(off['configuration']['model'], original['configuration']['model'])
        enabled, _ = declare_job(original, 'on', factor(branch=True))
        control = unwired_control_job(enabled, 'unwired')
        expected = deepcopy(enabled['configuration']['model']);expected['inhibition'] = []
        self.assertEqual(control['configuration']['model'], expected)
        self.assertNotEqual(control['sha256'], enabled['sha256'])

    def test_extra_cable_does_not_expand_the_search_input_domain(self):
        for branch in (False, True):
            original = job(cold7(branch=branch, n=4))
            declared, report = declare_job(original, 'headroom', factor(branch=branch))
            m = declared['configuration']['model']
            self.assertEqual(m['maximum_cable_length'], 16)
            self.assertEqual(m['allocated_cable_lengths'], [9] if branch else [9]*4)
            self.assertEqual(declared['configuration']['search'], original['configuration']['search'])
            self.assertEqual(report['added_cable_capacity'], 8)

    def test_corrupt_or_inert_factors_cannot_reach_an_expensive_train(self):
        original = job(cold7(branch=True, n=4))
        for key, value in [('schema_version', True), ('mode', 'unknown'), ('unknown', 1),
                           ('segment_delta', True), ('segment_delta', 0), ('segment_alpha', 0),
                           ('segment_alpha', float('nan')), ('segment_alpha', float('inf')),
                           ('branch_next_resistance', False)]:
            bad = factor(branch=True);bad[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(EvidenceError):
                declare_job(original, 'invalid', bad)
        bad = factor('next_segment', True);bad['segment_alpha'] = 1.
        with self.assertRaisesRegex(EvidenceError, 'inert_segment'):
            declare_job(original, 'inert', bad)

    def test_existing_rules_and_missing_effective_input_resistance_are_rejected(self):
        original = job(cold7())
        original['configuration']['model']['inhibition'] = [dict(input_index=0, offset=1, resistance=1.)]
        original['sha256'] = digest({k:v for k,v in original.items() if k != 'sha256'})
        with self.assertRaisesRegex(EvidenceError, 'unmodified_source'):
            declare_job(original, 'overwrite', factor())
        original = job(cold7());original['configuration']['model']['inputs'][0]['resistance'] = None
        original['sha256'] = digest({k:v for k,v in original.items() if k != 'sha256'})
        with self.assertRaises(EvidenceError):
            declare_job(original, 'unknown', factor())
