"""New full-matrix routing checks against actual immutable published sources.

Run only in the bounded server15 qualifier. No compiler, Native or model.
Capacity-audit binding is deliberately tested only after its real closure.
"""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

import p7_scientific_input_scope as routing

ACTUAL = None


class ScientificRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if ACTUAL is None:
            raise RuntimeError('actual_server15_closed_audit_context_required')
        cls.x = ACTUAL
        cls.scope = routing.ScientificScope(ACTUAL['index'], ACTUAL['load'], ACTUAL['root'],
                                           ACTUAL['data'], ACTUAL['pending'])

    def test_exact_whole_matrix_matches_all310_real_capacity_rows(self):
        rows = self.scope.validate_counts(self.x['proof'], self.x['counts'])
        self.assertEqual(len(rows), 310)
        summary = self.scope.summary()
        self.assertEqual((summary['cases'], summary['groups'], summary['parents']), (16740, 1674, 310))
        self.assertFalse(summary['runtime_execution_authorized'])
        self.assertFalse(summary['resources_reserved'])
        for parent, row in rows.items():
            for batch in range(54):
                case = self.scope.case(parent+f'__batch{batch:03d}')
                self.assertEqual(self.scope.lookup(case['gate']), case)
                self.assertEqual(case['model_id'], parent)

    def test_partial_or_reordered_matrix_is_rejected(self):
        value = deepcopy(self.x['index']);value['groups'] = value['groups'][:-1]
        with self.assertRaisesRegex(ValueError, 'whole_declared_index'):
            routing.ScientificScope(value, self.x['load'], self.x['root'], self.x['data'], self.x['pending'])
        value = deepcopy(self.x['index']);value['groups'][0], value['groups'][1] = value['groups'][1], value['groups'][0]
        with self.assertRaisesRegex(ValueError, 'ordered_group_record'):
            routing.ScientificScope(value, self.x['load'], self.x['root'], self.x['data'], self.x['pending'])

    def test_group_source_byte_mutation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'source_record_bytes'):
            routing.ScientificScope(self.x['index'], lambda name:self.x['load'](name)+b' ',
                                    self.x['root'], self.x['data'], self.x['pending'])

    def test_unknown_scientific_gate_cannot_use_historical_fallback(self):
        case = self.scope.case(self.x['counts']['rows'][0]['representative'])
        gate = Path(case['gate'])
        for altered in (gate.with_name(gate.name.replace('-c00-', '-c10-')) if '-c00-' in gate.name else
                        gate.with_name(gate.name+'-unknown'), gate.with_name('p7g-unknown'),
                        Path(self.x['data'])/'Experiments'/gate.name):
            with self.subTest(path=str(altered)):
                with self.assertRaisesRegex(ValueError, 'unknown_scientific_gate'):
                    self.scope.lookup(altered)
        with self.assertRaisesRegex(ValueError, 'canonical_gate_spelling'):
            self.scope.lookup(str(gate.parent)+'\\.\\'+gate.name)
        with self.assertRaisesRegex(ValueError, 'exact_declared_gate_spelling'):
            self.scope.lookup(str(gate).upper())
        self.assertIsNone(self.scope.lookup(self.x['legacy_gate']))
        self.assertIsNone(self.scope.lookup(self.x['control_gate']))

    def test_partial_or_promoted_audit_is_rejected(self):
        for changes in (dict(parents_resolved=309), dict(parent_error_count=1),
                        dict(scientific_P7_admitted=True), dict(dynamic_bytes_not_yet_measured=False),
                        dict(maximum_members64_sufficient_for_all310=False)):
            with self.subTest(changes=changes):
                proof = deepcopy(self.x['proof']);proof.update(changes)
                with self.assertRaisesRegex(ValueError, 'complete_actual_capacity_audit_required'):
                    self.scope.validate_counts(proof, self.x['counts'])
        counts = deepcopy(self.x['counts']);counts['rows'][1] = deepcopy(counts['rows'][0])
        with self.assertRaisesRegex(ValueError, 'actual_parent_capacity_row'):
            self.scope.validate_counts(self.x['proof'], counts)

    def test_real_control_inputs_project_full_science_without_dropping_parents(self):
        capacity, bundler = self.x['capacity'], self.x['bundler']
        actual = self.x['control_rows']
        static = [r for r in actual if r['name'] != 'main_capacity_ticket']
        dynamic = []
        # Schema-valid prospective declarations use actual closed metadata
        # references. They are never packaged, read as real future documents,
        # written to NativeChecks or presented to a model.
        for i, name in enumerate(routing.DYNAMIC):
            dynamic.append(dict(actual[-1], name=name,
                                path=str(Path(self.x['scratch'])/f'prospective-role-{i}.json')))
        rows = static+dynamic
        scope = routing.validate_created_rows(capacity, bundler, rows, static, len(static))
        self.assertEqual(scope['members'], len(static)+8)
        for bad in (rows[:-1], [*rows, dict(dynamic[0], name='extra_role', path=str(Path(self.x['scratch'])/'extra.json'))],
                    [*static[1:], *dynamic], [*static, *reversed(dynamic)]):
            with self.subTest(members=len(bad)):
                with self.assertRaises((ValueError, RuntimeError)):
                    routing.validate_created_rows(capacity, bundler, bad, static, len(static))

    def test_three_routes_are_disjoint_and_restore_imports_after_missing_scientific_receipt(self):
        capacity, adapter = self.x['capacity'], self.x['adapter']
        original = self.x['original_bundle']
        case = self.scope.case(self.x['counts']['rows'][0]['representative'])
        science, control, legacy = map(Path, (case['gate'], self.x['control_gate'], self.x['legacy_gate']))
        events = []
        def verify_scientific(gate, selected):
            events.append(('science', str(gate), selected['case_id']))
            raise ValueError('missing_actual_scientific_receipt')
        def verify_control(gate):events.append(('control', str(gate)))
        adapted = capacity.module(self.x['raw_bundle'])
        # Stub the physical package reader, retaining the actual installed
        # dispatch and receipt callbacks. No future science files are invented.
        with patch.object(original, 'verify_gate', side_effect=lambda gate:events.append(('legacy', str(gate)))), \
             patch.object(adapted, 'verify_gate', side_effect=lambda gate:events.append(('physical64', str(gate)))), \
             patch.object(capacity, 'module', return_value=adapted):
            with routing.installed_bundle(self.scope, adapter, capacity, self.x['raw_bundle'],
                    control_scope=lambda gate:gate == control, verify_scientific=verify_scientific,
                    verify_control=verify_control) as current:
                self.assertIsNot(current, original)
                self.assertEqual((current.MAXIMUM_MEMBERS, original.MAXIMUM_MEMBERS), (64, 32))
                current.verify_gate(legacy)
                with self.assertRaisesRegex(ValueError, 'unknown_scientific_gate'):
                    current.verify_gate(science.with_name('p7g-unknown'))
                with self.assertRaisesRegex(ValueError, 'missing_actual_scientific_receipt'):
                    current.verify_gate(science)
                current.verify_gate(control)
        self.assertEqual([row[0] for row in events], ['legacy', 'physical64', 'science', 'physical64', 'control'])
        import importlib
        self.assertIs(importlib.import_module(capacity.BASE_MODULE), original)

    def test_reader_only_profile_refuses_creation_before_any_io(self):
        capacity, adapter = self.x['capacity'], self.x['adapter']
        adapted = capacity.module(self.x['raw_bundle'])
        case = self.scope.case(self.x['counts']['rows'][0]['representative'])
        with patch.object(adapted, 'create', side_effect=AssertionError('unexpected_bundle_io')) as io, \
             patch.object(capacity, 'module', return_value=adapted):
            with routing.installed_bundle(self.scope, adapter, capacity, self.x['raw_bundle'],
                    control_scope=lambda gate:False, verify_scientific=lambda *args:None,
                    verify_control=lambda *args:None) as current:
                with self.assertRaisesRegex(ValueError, 'explicit_scientific_creation_only'):
                    current.create([], Path(case['gate'])/'external-inputs.bundle.json')
            io.assert_not_called()


if __name__ == '__main__':
    raise SystemExit('Run the bounded server15 qualifier with actual published context')
