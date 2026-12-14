"""Four affected controls after the original474 pre-model family refusal.

The ten closed473 checks are retained as evidence, never replayed wholesale.
"""
import json
from pathlib import Path
import sys
import unittest
import p7_scientific_operations as operations

ACTUAL = None
OUTPUT = None
PROBES = {}
PARENT_PROBE_PASSED = False


class ScientificOperations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if ACTUAL is None or OUTPUT is None:raise RuntimeError('real_closed_prior473_context_required')
        cls.x = ACTUAL

    def owned(self, name, role, arguments, memory=operations.GIB, processes=8, wall=300):
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        folder = OUTPUT/name
        with OwnedWorker(python=sys.executable, entry=self.x.entry_paths[role], arguments=arguments,
                output=folder, memory_bytes=memory, maximum_processes=processes,
                maximum_wall_seconds=wall) as worker:
            closed = worker.wait()
        raw = (folder/'stdout.log').read_bytes()
        self.assertLessEqual(len(raw), operations.MIB)
        self.assertTrue(operations.natural(closed), (folder/'stderr.log').read_text(errors='replace'))
        return folder, closed, json.loads(raw)

    def test_00_closed_prior_and_actual_complete_controller_family(self):
        self.assertEqual(len(self.x.counts), 310)
        self.assertEqual(self.x.scope.summary()['cases'], 16740)
        self.assertEqual(self.x.scope.summary()['groups'], 1674)
        self.assertFalse(self.x.binding['runtime_execution_authorized'])
        old = operations.read(operations.C/'p7-scientific-matrix474-job-01/result.json')
        self.assertEqual(old['execution'], 'process_error')
        self.assertEqual(old['returncode'], 1)
        self.assertTrue(old['all_processes_closed'])
        self.assertFalse(old['descendants_terminated'])
        self.assertEqual(old['process_times']['creation_filetime'], '134413500424100248')
        self.assertEqual(old['process_times']['exit_filetime'], '134413500667698048')
        self.assertFalse((operations.D/'Experiments/p7m-4683d09e-slice-01').exists())
        with operations.installed(self.x):
            modules = operations.modules(self.x)
            import run_robustness_control_controller as controller
            ids = controller.names(operations.ROOT, self.x.plan['controlled_condition_id'])
            self.assertEqual(ids['execution'], self.x.plan['control_family']+'-execution-01')
            self.assertEqual(str(operations.D/'Seals'/ids['execution']/'pointer.archive.json'),
                             self.x.plan['original_execution_pointer'])
            self.assertEqual(self.x.plan['control_family'], 'p7wc-4683d09e-42780600b185')
            self.assertEqual(modules['gate'].__axone_scientific_entries__['ast_changes'], ())

    def test_10_all_four_affected_actual_entries_load_qualified_projected_controller(self):
        for role in operations.ACTORS:
            with self.subTest(role=role):
                folder, closed, value = self.owned('actual-role-'+role, role, ['--source-role-probe'])
                self.assertEqual(value['role'], role)
                self.assertEqual(value['entry'], operations.record(self.x.entry_paths[role]))
                self.assertEqual(value['scope'], self.x.scope.summary())
                self.assertEqual((value['maximum_members'], value['control_maximum_members']), (128, 64))
                self.assertTrue(value['kernel_job_verified'])
                self.assertFalse(value['models_executed'])
                PROBES[role] = dict(folder=str(folder), job=closed, entry=value['entry'])

    def test_20_actual_new_gate_child_uses_actual_slot_job(self):
        global PARENT_PROBE_PASSED
        folder, closed, value = self.owned('real-parent-kernel', 'group', ['--slot-kernel-probe'],
                                         memory=2*operations.GIB, processes=16, wall=86700)
        self.assertTrue(value['slot_job_membership_observed'])
        self.assertEqual(value['slot_identity']['job_name'], closed['job_name'])
        self.assertFalse(value['models_executed'])
        PARENT_PROBE_PASSED = True

    def test_30_full_actual_control_admission_reads_retained_all11_without_model(self):
        with operations.installed(self.x):
            modules = operations.modules(self.x)
            admission = modules['group'].admission
            seal = operations.load('P7_control475_actual_sealer', operations.VIEW/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
            value = admission.verify_control(operations.D, operations.VIEW, operations.ROOT, seal,
                Path(self.x.plan['original_analysis_pointer']), Path(self.x.plan['original_execution_pointer']))
        self.assertEqual(value['workers'], 10)
        self.assertEqual(value['source_commit'], operations.ROOT)
        self.assertTrue(value['runtime_execution_authorized'])
        self.assertTrue(value['live_quantity_registry_rechecked'])
        self.assertFalse(value['models_executed_by_verifier'])
        self.assertEqual(value['host_resource_profile'], self.x.control_binding)
        self.assertEqual(value['control_execution_pointer'], operations.record(self.x.plan['original_execution_pointer']))
        self.assertEqual(value['control_analysis_pointer'], operations.record(self.x.plan['original_analysis_pointer']))
        operations.save(OUTPUT/'actual-complete-control-admission.json', value)


if __name__ == '__main__':raise SystemExit('Use the bounded server15 affected-control qualifier')
