"""Engineering orchestration metadata and real SQLite quota tests; no Native."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_robustness_engineering_pipeline as p
from main_capacity import DiskCapacity

ROOT = '0'*40
CASE = 'span25_uniform_managed__batch000'


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.names = p.layout(ROOT, CASE, False, 1)
        self.pointer = {'manifest': {'sha256': '1'*64}}
        self.analysis = {'kind': 'axone_robustness_batch_analysis', 'analysis_complete': True,
                         'native_execution_verified': True, 'case_id': CASE, 'source_commit': ROOT,
                         'native_manifest_sha256': '1'*64, 'models_executed': False,
                         'training_performed': False, 'calibration_performed': False}
        self.closed = {'kind': 'axone_windows_owned_worker_result', 'ownership_scope': 'bound_windows_worker_job',
                       'all_processes_closed': True, 'returncode': 0}

    def test_native_attempt_is_stable_across_reader_only_runs(self):
        self.assertEqual(self.names['native'], p.layout(ROOT, CASE, True, 2)['native'])
        self.assertNotEqual(self.names['analysis'], p.layout(ROOT, CASE, True, 2)['analysis'])
    def test_first_native_attempt_cannot_be_requested_as_an_automatic_retry(self):
        with self.assertRaisesRegex(ValueError, 'reader_only_number'):p.layout(ROOT, CASE, False, 2)
    def test_reader_only_must_use_new_analysis_number(self):
        with self.assertRaises(ValueError):p.layout(ROOT, CASE, True, 1)
    def test_case_or_source_change_changes_output_namespace(self):
        self.assertNotEqual(self.names['native'], p.layout('1'*40, CASE, False, 1)['native'])
        self.assertNotEqual(self.names['native'], p.layout(ROOT, 'span25_hetero_managed__batch000', False, 1)['native'])
    def test_boolean_attempt_number_refused(self):
        with self.assertRaises(ValueError):p.layout(ROOT, CASE, False, True)
    def test_full_execution_reserves_native_and_two_metadata_outputs(self):
        rows = p.allocation_requests(self.names, CASE, ROOT, False)
        self.assertEqual(len(rows), 3)
        self.assertEqual([r['purpose'] for r in rows], ['native','analysis','analysis'])
        self.assertEqual(rows[0]['amount'], 9*1024**3)
    def test_reader_only_never_reserves_new_native_data(self):
        rows = p.allocation_requests(p.layout(ROOT, CASE, True, 2), CASE, ROOT, True)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r['purpose']=='analysis' for r in rows))
    def test_distinct_nonce_for_each_allocation(self):
        rows = p.allocation_requests(self.names, CASE, ROOT, False)
        self.assertEqual(len({r['owner_nonce'] for r in rows}), 3)
    def test_real_SQLite_preallocated_ticket_set_is_admitted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);data = root/'data';data.mkdir()
            pool = DiskCapacity.create(root/'registry', data, p.h.ARCHIVE, 'UNIT_TEST_ONLY', 16*1024**3)
            rows = p.allocation_requests(self.names, CASE, ROOT, False);paths = pool.reserve_many(rows)
            request = {'tickets': {k:str(v) for k,v in paths.items()}, 'owner_nonces': {r['attempt_id']:r['owner_nonce'] for r in rows}}
            accepted = p.admit_tickets(pool, request, self.names, CASE, ROOT, False)
            self.assertEqual(set(accepted), set(paths))
    def test_wrong_owner_nonce_cannot_borrow_real_quantity_ticket(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);data = root/'data';data.mkdir()
            pool = DiskCapacity.create(root/'registry', data, p.h.ARCHIVE, 'UNIT_TEST_ONLY', 16*1024**3)
            rows = p.allocation_requests(self.names, CASE, ROOT, False);paths = pool.reserve_many(rows)
            request = {'tickets': {k:str(v) for k,v in paths.items()}, 'owner_nonces': {r['attempt_id']:'wrong' for r in rows}}
            with self.assertRaisesRegex(ValueError, 'preallocated_ticket_owner'):p.admit_tickets(pool, request, self.names, CASE, ROOT, False)
    def test_missing_preallocated_ticket_refused_before_any_model(self):
        with self.assertRaisesRegex(ValueError, 'exact_preallocated_tickets'):
            p.admit_tickets(None, {'tickets':{},'owner_nonces':{}}, self.names, CASE, ROOT, False)
    def test_reader_result_is_bound_to_actual_native_manifest(self):p.verify_reader(self.analysis, CASE, ROOT, self.pointer)
    def test_reader_cannot_change_case_or_source_or_native(self):
        for change in ({'case_id':'other'}, {'source_commit':'2'*40}, {'native_manifest_sha256':'2'*64}):
            with self.assertRaises(ValueError):p.verify_reader(dict(self.analysis, **change), CASE, ROOT, self.pointer)
    def test_reader_must_not_train_calibrate_or_execute_a_model(self):
        for key in ('models_executed','training_performed','calibration_performed'):
            with self.assertRaises(ValueError):p.verify_reader(dict(self.analysis, **{key:True}), CASE, ROOT, self.pointer)
    def test_incomplete_or_unverified_reader_result_refused(self):
        for key in ('analysis_complete','native_execution_verified'):
            with self.assertRaises(ValueError):p.verify_reader(dict(self.analysis, **{key:False}), CASE, ROOT, self.pointer)
    def test_closed_worker_identity_is_required(self):
        p.verify_closed(self.closed)
        for change in ({'all_processes_closed':False}, {'ownership_scope':'PID_only'}, {'returncode':True}):
            with self.assertRaises(ValueError):p.verify_closed(dict(self.closed, **change))
    def test_metadata_size_and_free_space_are_separate_guards(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'x.log';path.write_bytes(b'abc')
            self.assertIsNone(p.output_stop([path], 80*1024**3))
            self.assertEqual(p.output_stop([path], 1), 'minimum_free_disk_bytes')
            with patch.object(p,'tree_bytes',return_value=p.META):
                self.assertEqual(p.output_stop([path],80*1024**3),'metadata_stop_threshold')
    def test_monitor_returns_actual_closed_worker_result(self):
        job = SimpleNamespace(poll=lambda:self.closed, cancel=lambda:None)
        with patch.object(p,'output_stop',return_value=None):
            result, reason = p.monitor_worker(job, [], Path('.'))
        self.assertIs(result,self.closed);self.assertIsNone(reason)
    def test_monitor_cancels_only_its_worker_when_P4_is_released(self):
        calls=[];job=SimpleNamespace(poll=lambda:None,cancel=lambda:(calls.append('owned_cancel') or self.closed))
        with patch.object(p,'output_stop',return_value=None),patch.object(p.compute,'handoff_changed',return_value='P4_publication_released'):
            result, reason=p.monitor_worker(job, [], Path('.'), {})
        self.assertEqual(calls,['owned_cancel']);self.assertEqual(reason,'P4_publication_released')
    def test_no_automatic_release_on_unknown_worker_closure(self):
        value=dict(self.closed,all_processes_closed=False,returncode=None)
        with self.assertRaisesRegex(ValueError,'owned_worker_closure_required'):p.verify_closed(value)


if __name__ == '__main__':unittest.main()
