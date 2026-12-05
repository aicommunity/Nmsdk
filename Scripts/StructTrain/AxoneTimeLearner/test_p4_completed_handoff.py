"""Terminal metadata and mutation guards; fixtures never admit real P7 work."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_completed_handoff as p
import robustness_compute_guard as guard


class CompletedP4(unittest.TestCase):
    def setUp(self):
        self.state = dict(root_commit=p.CONTROL_ROOT, finished=True, complete=True, training_matrix_complete=True)
        self.progress = dict(control_root_commit=p.CONTROL_ROOT, phase='training_matrix_closed_independent_evaluation_pending')
        self.matrix = dict(kind='axone_main_group_matrix_dispatch', schema_version=1, root_commit='a'*40,
            finished=True, analysis_complete=True, training_matrix_complete=True,
            classification_evaluated=False, scientific_matrix_complete=False,
            cases=[dict(case_id=name, training_complete=False) for name in sorted(p.phase.all_ids())],
            native_groups=[dict(group_id=str(i), group_pointer={'path':'pointer'+str(i)},
                root_commit='a'*40, native_cases=10, all_owned_jobs_closed=True) for i in range(26)])

    def test_01_terminal_flags_alone_are_only_a_metadata_component(self):
        self.assertIsNone(p.terminal(self.state, self.progress, False))

    def test_02_live_controller_cannot_be_terminal(self):
        with self.assertRaisesRegex(ValueError, 'closed_controller'):p.terminal(self.state, self.progress, True)

    def test_03_integer_flags_cannot_impersonate_closed_controller(self):
        for key in ('finished', 'complete', 'training_matrix_complete'):
            with self.assertRaises(ValueError):p.terminal(dict(self.state, **{key:1}), self.progress, False)

    def test_04_other_source_or_phase_cannot_be_terminal(self):
        for value in (dict(self.progress, control_root_commit='b'*40), dict(self.progress, phase='building')):
            with self.assertRaises(ValueError):p.terminal(self.state, value, False)

    def test_05_negative_train_outcomes_are_not_dropped(self):
        self.assertIsNone(p.inventory(self.matrix, 'a'*40))
        self.assertTrue(all(row['training_complete'] is False for row in self.matrix['cases']))

    def test_06_missing_or_duplicate_case_is_refused(self):
        for duplicate in (False, True):
            value=deepcopy(self.matrix)
            if duplicate:value['cases'][-1]=value['cases'][0]
            else:value['cases'].pop()
            with self.assertRaisesRegex(ValueError, 'all_260'):p.inventory(value, 'a'*40)

    def test_07_changed_execution_source_or_terminal_flags_are_refused(self):
        for change in ({'root_commit':'b'*40}, {'finished':False}, {'analysis_complete':1}, {'error':'failed'}):
            with self.assertRaises(ValueError):p.inventory(dict(self.matrix, **change), 'a'*40)

    def test_08_unknown_training_outcome_is_not_coerced(self):
        value=deepcopy(self.matrix);value['cases'][0]['training_complete']=0
        with self.assertRaisesRegex(ValueError, 'all_260'):p.inventory(value, 'a'*40)

    def test_09_missing_or_reused_group_is_refused(self):
        for duplicate in (False, True):
            value=deepcopy(self.matrix)
            if duplicate:value['native_groups'][-1]['group_id']=value['native_groups'][0]['group_id']
            else:value['native_groups'].pop()
            with self.assertRaisesRegex(ValueError, 'all_26'):p.inventory(value, 'a'*40)

    def test_10_duplicate_group_pointer_cannot_replace_missing_evidence(self):
        value=deepcopy(self.matrix);value['native_groups'][-1]['group_pointer']=value['native_groups'][0]['group_pointer']
        with self.assertRaisesRegex(ValueError, 'all_26'):p.inventory(value, 'a'*40)

    def test_11_false_group_closure_is_refused(self):
        value=deepcopy(self.matrix);value['native_groups'][-1]['all_owned_jobs_closed']=False
        with self.assertRaisesRegex(ValueError, 'all_26'):p.inventory(value, 'a'*40)

    def test_12_training_matrix_cannot_claim_independent_classification(self):
        with self.assertRaises(ValueError):p.inventory(dict(self.matrix, classification_evaluated=True), 'a'*40)

    def test_13_missing_real_publication_is_not_substituted(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(FileNotFoundError):p.publication(Path(temporary), {})

    def test_14_incomplete_controller_stops_before_archive_reads(self):
        with self.assertRaisesRegex(ValueError, 'closed_controller'):
            p.readback(Path('absent'), Path('absent'), {}, dict(self.state, complete=False), self.progress, None, False)

    def monitor_fixture(self, directory):
        folder=Path(directory)
        for name in p.FILES:(folder/name).write_bytes(b'closed')
        pointer=folder/'pointer.archive.json';pointer.write_bytes(b'pointer')
        return {'P4_barrier_mode':'closed_training_matrix_read_back', 'P4_control_directory':str(folder),
            'P4_terminal_readback':{'control_records':{name:p.record(folder/name) for name in p.FILES},
                'matrix_pointer':{'path':str(pointer), **p.record(pointer)}}}

    def test_15_stable_closed_publication_is_not_a_release_signal(self):
        with tempfile.TemporaryDirectory() as temporary:
            self.assertIsNone(guard.handoff_changed(self.monitor_fixture(temporary)))

    def test_16_changed_controller_record_stops_only_our_P7_work(self):
        with tempfile.TemporaryDirectory() as temporary:
            value=self.monitor_fixture(temporary);(Path(temporary)/'progress.json').write_bytes(b'changed')
            self.assertEqual(guard.handoff_changed(value), 'P4_closed_control_changed')

    def test_17_missing_publication_stops_the_closed_boundary_monitor(self):
        with tempfile.TemporaryDirectory() as temporary:
            value=self.monitor_fixture(temporary);(Path(temporary)/'publication.json').unlink()
            self.assertEqual(guard.handoff_changed(value), 'P4_closed_control_changed')

    def test_18_changed_matrix_pointer_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            value=self.monitor_fixture(temporary);(Path(temporary)/'pointer.archive.json').write_bytes(b'changed')
            self.assertEqual(guard.handoff_changed(value), 'P4_closed_matrix_pointer_changed')


if __name__ == '__main__':unittest.main()
