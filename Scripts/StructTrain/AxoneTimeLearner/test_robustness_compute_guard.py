"""Pure handoff checks; positive metadata fixtures never authorize a model."""
from copy import deepcopy
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_compute_guard as p


class ComputeGuard(unittest.TestCase):
    def setUp(self):
        self.launch = {'process_id': 7, 'process_creation_utc': '2026-01-01T00:00:00.0000000Z'}
        self.rows = [{'pid': 7, 'name': 'powershell.exe', 'creation_utc': self.launch['process_creation_utc']}]
        self.state = {'finished': False, 'complete': False, 'training_matrix_complete': False}
        self.progress = {'phase': 'waiting_for_publication'}
        self.matrix = {'kind': 'axone_local_evaluation_group_matrix_dispatch', 'root_commit': '0'*40,
                       'analysis_complete': True, 'evaluation_matrix_complete': True,
                       'cases': [{'case_id': f'span{s}_{state}_{rule}'} for s in (25,50,100,200,480)
                                 for state in ('uniform','hetero') for rule in
                                 ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')],
                       'native_groups': [{'span_ms': span} for span in (25,50,100,200,480)]}

    def barrier(self, **kw):
        args = dict(state=self.state, progress=self.progress, launch=self.launch, rows=self.rows,
                    publication_exists=False, request_exists=True);args.update(kw)
        return p.p4_barrier(**args)

    def test_idle_service_inventory_is_not_blocked(self):p.require_idle(self.rows)
    def test_empty_inventory_cannot_establish_idle(self):
        with self.assertRaisesRegex(ValueError, 'actual_nonempty_inventory'):p.require_idle([])
    def test_native_model_blocks_even_without_command_line(self):
        with self.assertRaisesRegex(ValueError, 'active_model_or_build'):
            p.require_idle([dict(self.rows[0], name='Test_PulseLib_StorageComponents.exe')])
    def test_other_pulselib_tests_also_block(self):
        self.assertEqual(len(p.blockers([dict(self.rows[0], name='Test_PulseLib_Custom.exe')])), 1)
    def test_each_build_tool_blocks(self):
        for name in p.BUILD_NAMES:
            with self.assertRaises(ValueError):p.require_idle([dict(self.rows[0], name=name)])
    def test_console_and_gui_models_block(self):
        for name in ('NeuroModelerConsole.exe', 'NeuroModeler.exe'):
            with self.assertRaises(ValueError):p.require_idle([dict(self.rows[0], name=name)])
    def test_process_names_are_case_insensitive(self):
        self.assertEqual(len(p.blockers([dict(self.rows[0], name='CL.EXE')])), 1)
    def test_owner_requires_creation_time_not_just_PID(self):
        self.assertTrue(p.owned_instance(self.rows, self.launch))
        self.assertFalse(p.owned_instance([dict(self.rows[0], creation_utc='later')], self.launch))
    def test_complete_matrix_contains_every_actual_declared_case(self):p.matrix_valid(self.matrix, '0'*40)
    def test_missing_case_is_refused(self):
        value = deepcopy(self.matrix);value['cases'].pop()
        with self.assertRaisesRegex(ValueError, 'complete_fifty_case_matrix'):p.matrix_valid(value, '0'*40)
    def test_duplicate_case_does_not_replace_missing_case(self):
        value = deepcopy(self.matrix);value['cases'][-1] = value['cases'][0]
        with self.assertRaises(ValueError):p.matrix_valid(value, '0'*40)
    def test_missing_or_duplicate_span_is_refused(self):
        value = deepcopy(self.matrix);value['native_groups'][-1] = {'span_ms': 25}
        with self.assertRaises(ValueError):p.matrix_valid(value, '0'*40)
    def test_other_source_or_false_completion_is_refused(self):
        for change in ({'root_commit': '1'*40}, {'analysis_complete': False}, {'evaluation_matrix_complete': 1}):
            with self.assertRaises(ValueError):p.matrix_valid(dict(self.matrix, **change), '0'*40)
    def test_live_P4_at_publication_barrier_is_distinct_from_completion(self):
        self.assertEqual(self.barrier(), 'live_publication_wait')
    def test_P4_publication_release_refuses_handoff(self):
        with self.assertRaisesRegex(ValueError, 'publication_already_present'):self.barrier(publication_exists=True)
    def test_P4_not_at_barrier_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'not_at_publication_barrier'):self.barrier(progress={'phase':'building'})
    def test_missing_P4_publication_request_is_refused(self):
        with self.assertRaises(ValueError):self.barrier(request_exists=False)
    def test_vanished_P4_without_terminal_state_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'missing_without_unused_terminal_state'):self.barrier(rows=[])
    def test_closed_unused_P4_is_not_mistaken_for_active_training(self):
        self.assertEqual(self.barrier(rows=[], state=dict(self.state, finished=True)), 'closed_before_full_training')
    def test_reused_PID_cannot_impersonate_original_P4_owner(self):
        with self.assertRaises(ValueError):self.barrier(rows=[dict(self.rows[0], creation_utc='later')])


if __name__ == '__main__':unittest.main()
