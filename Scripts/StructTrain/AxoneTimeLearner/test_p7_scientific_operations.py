"""Ten actual integration controls; never reserve or execute scientific cases."""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

import p7_scientific_operations as operations

ACTUAL = None
OUTPUT = None
PROBES = {}
PARENT_PROBE_PASSED = False


class ScientificOperations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if ACTUAL is None or OUTPUT is None:raise RuntimeError('closed_real_server15_integration_context_required')
        cls.x = ACTUAL

    def owned(self, name, role, arguments, memory=operations.GIB, processes=8, wall=300):
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        folder = OUTPUT/name
        with OwnedWorker(python=__import__('sys').executable, entry=self.x.entry_paths[role], arguments=arguments,
                         output=folder, memory_bytes=memory, maximum_processes=processes,
                         maximum_wall_seconds=wall) as worker:
            closed = worker.wait()
        raw = (folder/'stdout.log').read_bytes()
        self.assertLessEqual(len(raw), operations.MIB)
        return folder, closed, raw

    def test_all_closed_components_preserve_full_scope_and_partial_parent_outcomes(self):
        self.assertEqual(len(self.x.counts), 310)
        self.assertEqual(self.x.scope.summary()['cases'], 16740)
        self.assertEqual(self.x.scope.summary()['groups'], 1674)
        self.assertFalse(self.x.binding['runtime_execution_authorized'])
        self.assertTrue(self.x.binding['separate_runtime_authority_required'])
        self.assertFalse(self.x.binding['automatic_native_retry_allowed'])

    def test_real_import_aliases_share_the_same_scientific_components(self):
        with operations.installed(self.x):
            modules = operations.modules(self.x)
            import robustness_group_admission as admission
            import robustness_archived_group as archived
            import robustness_group_resume as resume
            import run_robustness_native_group as group
            self.assertIs(modules['group'], group)
            self.assertIs(group.admission, admission)
            self.assertIs(group.archived, archived)
            self.assertIs(resume.group, group)
            self.assertIs(modules['matrix'].g, group)
            self.assertEqual(modules['gate'].__axone_scientific_entries__['ast_changes'], ())
            self.assertEqual(group.__axone_scientific_entries__['base_blob'], self.x.entries.BASE['group'][1])

    def test_fresh_all_four_actual_entries_load_input128_in_owned_jobs(self):
        for role in operations.ACTORS:
            with self.subTest(role=role):
                folder, closed, raw = self.owned('actual-role-'+role, role, ['--source-role-probe'])
                self.assertTrue(operations.natural(closed), (folder/'stderr.log').read_text(errors='replace'))
                value = json.loads(raw)
                self.assertEqual(value['role'], role)
                self.assertEqual(value['entry'], operations.record(self.x.entry_paths[role]))
                self.assertEqual(value['scope'], self.x.scope.summary())
                self.assertEqual(value['maximum_members'], 128)
                self.assertEqual(value['control_maximum_members'], 64)
                self.assertTrue(value['kernel_job_verified'])
                self.assertFalse(value['models_executed'])
                self.assertFalse(value['runtime_execution_authorized'])
                PROBES[role] = dict(folder=str(folder), job=closed, entry=value['entry'])

    def test_actual_gate_child_belongs_to_actual_scientific_slot_job(self):
        global PARENT_PROBE_PASSED
        folder, closed, raw = self.owned('real-parent-kernel', 'group', ['--slot-kernel-probe'],
                                         memory=2*operations.GIB, processes=16, wall=86700)
        self.assertTrue(operations.natural(closed), (folder/'stderr.log').read_text(errors='replace'))
        value = json.loads(raw)
        self.assertTrue(value['slot_job_membership_observed'])
        self.assertEqual(value['slot_identity']['job_name'], closed['job_name'])
        self.assertFalse(value['models_executed'])
        PARENT_PROBE_PASSED = True

    def test_wrong_actual_parent_budget_is_rejected_before_gate_or_model(self):
        folder, closed, raw = self.owned('wrong-parent-budget', 'group', ['--slot-kernel-probe'])
        self.assertEqual(closed['returncode'], 1)
        self.assertTrue(closed['all_processes_closed'])
        self.assertFalse(closed['descendants_terminated'])
        self.assertIn('actual_actor_kernel_entry_and_budget', (folder/'stderr.log').read_text(errors='replace'))
        self.assertEqual(raw, b'')

    def test_reader_mode_rejects_bundle_creation_before_any_file_io(self):
        first = next(iter(self.x.counts.values()))['representative']
        case = self.x.scope.case(first)
        with operations.installed(self.x) as bundle:
            with self.assertRaisesRegex(ValueError, 'explicit_scientific_creation_only'):
                bundle.create([], Path(case['gate'])/'external-inputs.bundle.json')
        self.assertFalse(Path(case['gate']).exists())

    def test_sealed_profile_must_be_present_and_exact(self):
        folder = OUTPUT/'profile-source-fixture-only';folder.mkdir()
        with self.assertRaises(FileNotFoundError):operations.require_profile(self.x, folder)
        operations.save(folder/'scientific-operational-profile.json', dict(self.x.binding, runtime_execution_authorized=True))
        with self.assertRaisesRegex(ValueError, 'sealed_actual_operational_profile'):
            operations.require_profile(self.x, folder)

    def test_changed_receipt_binding_cannot_borrow_a_kernel_flag(self):
        case = self.x.scope.case(next(iter(self.x.counts.values()))['representative'])
        value = dict(kind='axone_P7_scientific_actual_input_capacity', schema_version=1,
                     operational_binding=dict(self.x.binding, root_commit='0'*40), scientific_case=case,
                     actual_parent_slot=dict(slot_job_membership_observed=True))
        with self.assertRaisesRegex(ValueError, 'exact_actual_scientific_input_receipt'):
            operations.receipt_fields_valid(self.x, value, case, {}, {})

    def test_source_stage_cannot_authorize_partial_or_retrying_runtime(self):
        candidate = dict(kind='axone_P7_scientific_runtime_authority', schema_version=1,
                         runtime_execution_allowed=True, automatic_native_retry_allowed=False,
                         operational_root=self.x.source['root_commit'], operational_bin=self.x.source['bin_commit'],
                         compiled_execution_root=operations.ROOT, cases=16740, groups=1674,
                         scope=self.x.scope.summary())
        for changes in (dict(runtime_execution_allowed=False), dict(automatic_native_retry_allowed=True),
                        dict(cases=16739), dict(groups=1673), dict(operational_root='0'*40)):
            with self.subTest(changes=changes):
                wrong = deepcopy(candidate);wrong.update(changes)
                with self.assertRaisesRegex(ValueError, 'full_published_runtime_authority'):
                    operations.authority_value(self.x, wrong)

    def test_process_local_loader_is_exact_closed_control_environment(self):
        previous = {k:os.environ.get(k) for k in ('PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM')}
        try:
            operations.apply_loader(self.x)
            self.assertEqual({k:os.environ.get(k) for k in previous}, self.x.binding['loader_environment'])
        finally:
            for key, value in previous.items():
                if value is None:os.environ.pop(key, None)
                else:os.environ[key] = value


if __name__ == '__main__':raise SystemExit('Use the bounded server15 operational qualifier')
