"""Controller metadata, real temporary SQLite quotas and owned-stop routing."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_robustness_control_controller as p
from main_capacity import DiskCapacity

ROOT = 'a'*40
CASE = 'span25_uniform_managed__batch000'


class Controller(unittest.TestCase):
    def setUp(self):self.names = p.names(ROOT, CASE)

    def test_exact_eleven_native_and_eleven_reader_names(self):
        self.assertEqual(list(self.names['cases']), p.c.CASES)
        self.assertEqual(list(self.names['readers']), p.c.CASES)
        self.assertEqual(len(set(self.names['cases'].values()) | set(self.names['readers'].values())), 22)

    def test_source_or_condition_change_has_fresh_control_namespace(self):
        self.assertNotEqual(self.names, p.names('b'*40, CASE))
        self.assertNotEqual(self.names, p.names(ROOT, 'span25_hetero_managed__batch000'))

    def test_invalid_source_or_case_is_rejected(self):
        for root, case in [('bad', CASE), (ROOT, '../escape')]:
            with self.assertRaises(ValueError):p.names(root, case)

    def test_all_twenty_five_allocations_are_one_atomic_request_inventory(self):
        rows = p.allocation_requests(self.names, CASE, ROOT, 123)
        self.assertEqual(len(rows), 25)
        self.assertEqual(len({row['attempt_id'] for row in rows}), 25)
        self.assertEqual(sum(row['purpose'] == 'native' for row in rows), 11)

    def test_native_quota_counts_all_eleven_eight_plus_one_GiB_limits(self):
        rows = p.allocation_requests(self.names, CASE, ROOT, 123)
        self.assertEqual(sum(row['amount'] for row in rows if row['purpose'] == 'native'), 99*p.GIB)

    def test_each_of_eleven_independent_readers_has_its_own_quota(self):
        rows = {row['attempt_id']:row for row in p.allocation_requests(self.names, CASE, ROOT, 123)}
        for name in self.names['readers'].values():
            self.assertEqual(rows[name]['amount'], p.META)
            self.assertEqual(rows[name]['purpose'], 'analysis')
        p.c.quantity_commit_valid({'exceeded_reservation':False, 'over_capacity':False})
        for value in ({'exceeded_reservation':True, 'over_capacity':False},
                      {'exceeded_reservation':False, 'over_capacity':True}, {}):
            with self.assertRaisesRegex(ValueError, 'quantity_commit_overrun'):p.c.quantity_commit_valid(value)

    def test_runtime_copies_and_original_registry_are_separately_reserved(self):
        rows = {row['attempt_id']:row for row in p.allocation_requests(self.names, CASE, ROOT, 123)}
        self.assertEqual(rows[self.names['runtimes']]['amount'], 11*123)
        self.assertEqual(rows[self.names['registry']]['amount'], p.META)
        self.assertEqual(rows[self.names['execution']]['amount'], 2*p.META)

    def test_aggregate_quantity_does_not_omit_metadata_or_retained_copies(self):
        rows = p.allocation_requests(self.names, CASE, ROOT, 123)
        self.assertEqual(sum(row['amount'] for row in rows), 99*p.GIB+14*p.META+11*123)

    def test_every_quantity_has_a_distinct_owner_nonce(self):
        rows = p.allocation_requests(self.names, CASE, ROOT, 123)
        self.assertEqual(len({row['owner_nonce'] for row in rows}), 25)

    def test_boolean_zero_and_excessive_runtime_copy_budget_are_rejected(self):
        for size in (True, 0, -1, 2*p.GIB):
            with self.assertRaisesRegex(ValueError, 'runtime_copy_budget'):
                p.allocation_requests(self.names, CASE, ROOT, size)

    def test_real_temporary_SQLite_admits_all_preallocated_tickets(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d);data = folder/'data';data.mkdir()
            pool = DiskCapacity.create(folder/'registry', data, p.c.b.h.ARCHIVE, 'UNIT_TEST_ONLY', 128*p.GIB)
            rows = p.allocation_requests(self.names, CASE, ROOT, 123);tickets = pool.reserve_many(rows)
            request = {'tickets': {key:str(path) for key,path in tickets.items()},
                       'owner_nonces': {row['attempt_id']:row['owner_nonce'] for row in rows}}
            p.admit_tickets(pool, request, self.names, CASE, ROOT, 123)
            with pool.transaction() as db:quantities = pool.quantities(db)
            self.assertEqual(quantities['reserved_bytes'], sum(row['amount'] for row in rows))
            self.assertEqual(quantities['committed_bytes'], 0)

    def test_wrong_nonce_cannot_borrow_a_real_quantity_ticket(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d);data = folder/'data';data.mkdir()
            pool = DiskCapacity.create(folder/'registry', data, p.c.b.h.ARCHIVE, 'UNIT_TEST_ONLY', 128*p.GIB)
            rows = p.allocation_requests(self.names, CASE, ROOT, 123);tickets = pool.reserve_many(rows)
            request = {'tickets': {key:str(path) for key,path in tickets.items()},
                       'owner_nonces': {row['attempt_id']:'wrong' for row in rows}}
            with self.assertRaisesRegex(ValueError, 'controller_ticket_nonce'):
                p.admit_tickets(pool, request, self.names, CASE, ROOT, 123)

    def test_missing_ticket_is_rejected_before_accessing_a_registry(self):
        with self.assertRaisesRegex(ValueError, 'exact_tickets'):
            p.admit_tickets(None, {'tickets':{},'owner_nonces':{}}, self.names, CASE, ROOT, 123)

    def test_unknown_extra_ticket_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError, 'exact_tickets'):
            p.admit_tickets(None, {'tickets':{'other':'path'},'owner_nonces':{'other':'nonce'}}, self.names, CASE, ROOT, 123)

    def test_all_readers_use_metadata_purpose_and_never_reserve_native_twice(self):
        rows = p.allocation_requests(self.names, CASE, ROOT, 123)
        readers = set(self.names['readers'].values())
        self.assertTrue(all(row['purpose'] == 'analysis' for row in rows if row['attempt_id'] in readers))

    def test_published_P4_handoff_stops_only_the_supplied_owned_job(self):
        calls = []
        job = SimpleNamespace(cancel=lambda:calls.append('cancel') or {'all_processes_closed':True},
                              poll=lambda:calls.append('poll') or None)
        with patch.object(p,'stop_reason',return_value='P4_publication_released'):
            result, reason = p.monitor(job, None, None, {})
        self.assertEqual(calls, ['cancel'])
        self.assertEqual(reason, 'P4_publication_released')
        self.assertTrue(result['all_processes_closed'])

    def test_group_monitor_waits_for_the_actual_group_result(self):
        result = {'all_owned_worker_jobs_closed': True}
        job = SimpleNamespace(cancel=lambda:None, poll=lambda:result)
        with patch.object(p,'stop_reason',return_value=None):
            self.assertEqual(p.monitor(job, None, None, {}, group=True), (result, None))

    def test_metadata_limit_is_independent_of_physical_free_space(self):
        with patch.object(p,'tree_bytes',return_value=2*p.META), patch.object(p.shutil,'disk_usage',return_value=SimpleNamespace(free=100*p.GIB)):
            self.assertEqual(p.stop_reason(None, None, {}), 'control_metadata_stop_threshold')
        calls = []
        job = SimpleNamespace(cancel=lambda:calls.append('cancel-reader') or {'all_processes_closed':True}, poll=lambda:None)
        with patch.object(p,'stop_reason',return_value=None), patch.object(p,'tree_bytes',return_value=p.META):
            result, reason = p.monitor(job, None, None, {}, reader_output=Path('unit-reader-only'))
        self.assertEqual(calls, ['cancel-reader'])
        self.assertEqual(reason, 'control_reader_metadata_stop_threshold')
        self.assertTrue(result['all_processes_closed'])

    def test_free_disk_reserve_is_checked_before_continuing(self):
        with patch.object(p,'tree_bytes',return_value=0), patch.object(p.shutil,'disk_usage',return_value=SimpleNamespace(free=1)):
            self.assertEqual(p.stop_reason(None, None, {}), 'control_minimum_free_disk')

    def test_successful_poll_does_not_imply_independent_aggregate_admission(self):
        job = SimpleNamespace(cancel=lambda:None, poll=lambda:{'all_processes_closed':True})
        with patch.object(p,'stop_reason',return_value=None):
            result, _ = p.monitor(job, None, None, {})
        self.assertNotIn('independent_group_audit_complete', result)
        self.assertNotIn('scientific_group_execution_accepted', result)


if __name__ == '__main__':
    unittest.main()
