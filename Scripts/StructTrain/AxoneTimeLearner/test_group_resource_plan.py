"""Boundary and refusal controls; no native execution or synthetic model data."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from group_resource_plan import GIB, plan_group


PROFILE = {
    'kind': 'axone_windows_group_resource_profile', 'schema_version': 1,
    'maximum_workers': 3, 'native_memory_bytes': 4*GIB,
    'worker_tree_memory_bytes': 9*GIB//2, 'coordinator_memory_bytes': GIB//2,
    'minimum_free_memory_bytes': 4*GIB, 'minimum_free_disk_bytes': 32*GIB,
    'data_root': r'E:\Nmsdk-AxoneTimeLearner-Data',
    'archive_id': '7d37d9df-beda-4bdd-9cc2-7068e364f154',
    'volume_serial': 'CC129017', 'execution_enabled': False}


def observation():
    return {'kind': 'axone_windows_group_resource_observation', 'schema_version': 1,
        'host': 'AQUA3060', 'volume_serial': PROFILE['volume_serial'], 'archive_id': PROFILE['archive_id'],
        'available_memory_bytes': 18*GIB, 'total_memory_bytes': 32*GIB,
        'free_disk_bytes': 100*GIB, 'registry_available_disk_bytes': 100*GIB,
        'physical_cores': 6, 'observed_utc': '2026-12-01T00:00:00Z', 'unfinished_owned_groups': 0}


def requests():
    root = PROFILE['data_root']
    return [dict(case_id='case_'+str(i), source_root_commit='a'*40,
        source_directory=r'C:\Projects\nmsdk-axone-sdks\aaaaaaaa',
        runtime_directory=root+'\\Runtime\\private-'+str(i), runtime_fingerprint='b'*64,
        output_directory=root+'\\NativeChecks\\private-'+str(i),
        maximum_primary_bytes=8*GIB, maximum_log_bytes=GIB) for i in range(4)]


class GroupResourcePlan(unittest.TestCase):
    def plan(self, profile=None, observed=None, cases=None):
        return plan_group(deepcopy(PROFILE if profile is None else profile),
                          observation() if observed is None else observed,
                          requests() if cases is None else cases)

    def test_exact_eighteen_gib_admits_three_then_defers_without_reordering(self):
        result = self.plan()
        self.assertEqual(result['worker_count'], 3)
        self.assertEqual(result['required_available_memory_bytes'], 18*GIB)
        self.assertEqual(result['whole_group_memory_limit_bytes'], 14*GIB)
        self.assertEqual(result['new_output_quantity_bytes'], 27*GIB)
        self.assertEqual(result['deferred_case_ids'], ['case_3'])
        self.assertIn('worker_or_core_limit', result['first_deferred_reasons'])

    def test_one_missing_byte_reduces_worker_count(self):
        observed = observation(); observed['available_memory_bytes'] -= 1
        self.assertEqual(self.plan(observed=observed)['worker_count'], 2)

    def test_no_memory_for_one_starts_none(self):
        observed = observation(); observed['available_memory_bytes'] = 9*GIB-1
        result = self.plan(observed=observed)
        self.assertEqual(result['worker_count'], 0)
        self.assertEqual(result['whole_group_memory_limit_bytes'], 0)
        self.assertEqual(result['new_output_quantity_bytes'], 0)
        self.assertEqual(result['deferred_case_ids'], ['case_'+str(i) for i in range(4)])

    def test_disk_os_and_declared_quantity_limit_independently(self):
        for field, value, reason in [('free_disk_bytes', 50*GIB-1, 'measured_free_disk'),
                                   ('registry_available_disk_bytes', 18*GIB-1, 'declared_remaining_disk_quantity')]:
            with self.subTest(field=field):
                observed = observation(); observed[field] = value
                result = self.plan(observed=observed)
                self.assertEqual(result['worker_count'], 1)
                self.assertIn(reason, result['first_deferred_reasons'])

    def test_coordinator_and_full_worker_tree_are_counted(self):
        profile = deepcopy(PROFILE); profile['coordinator_memory_bytes'] = GIB
        self.assertEqual(self.plan(profile=profile)['worker_count'], 2)
        observed = observation(); observed['available_memory_bytes'] = 17*GIB
        self.assertEqual(self.plan(observed=observed)['worker_count'], 2)

    def test_physical_cores_limit_parallelism(self):
        observed = observation(); observed['physical_cores'] = 1
        self.assertEqual(self.plan(observed=observed)['worker_count'], 1)

    def test_unknown_or_unfinished_group_never_refunds_resources(self):
        for value in (1, -1, None, False, '0'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'unfinished_owner'):
                observed = observation(); observed['unfinished_owned_groups'] = value
                self.plan(observed=observed)

    def test_same_pid_after_reboot_cannot_be_used_as_resource_release(self):
        observed = observation(); observed.update(owner_pid=1234, owner_exited=True)
        with self.assertRaisesRegex(ValueError, 'observation_schema'):
            self.plan(observed=observed)

    def test_runtime_copies_and_outputs_must_be_distinct(self):
        for field in ('runtime_directory', 'output_directory'):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'directories_overlap'):
                cases = requests(); cases[1][field] = cases[0][field].lower()
                self.plan(cases=cases)

    def test_nested_directory_alias_is_also_rejected(self):
        cases = requests(); cases[1]['output_directory'] = cases[0]['output_directory']+'\\nested'
        with self.assertRaisesRegex(ValueError, 'directories_overlap'):
            self.plan(cases=cases)

    def test_unc_parent_dot_ads_and_repeated_separators_are_refused(self):
        for value in (r'\\10.245.1.15\E\data', r'E:\x\..\data', r'E:\x\data.',
                      r'E:\x\data:stream', 'E:\\\\x', r'E:\x\*'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'group_path'):
                cases = requests(); cases[0]['runtime_directory'] = value
                self.plan(cases=cases)

    def test_wrong_volume_archive_host_and_memory_are_refused(self):
        for field, value, reason in [('host','OTHER','identity'), ('volume_serial','BAD','identity'),
             ('archive_id','wrong','identity'), ('available_memory_bytes',33*GIB,'impossible_memory')]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, reason):
                observed = observation(); observed[field] = value
                self.plan(observed=observed)

    def test_duplicate_and_mixed_source_cases_are_refused(self):
        cases = requests(); cases[1]['case_id'] = cases[0]['case_id']
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.plan(cases=cases)
        cases = requests(); cases[1]['source_root_commit'] = 'c'*40
        with self.assertRaisesRegex(ValueError, 'mixed_source_roots'):
            self.plan(cases=cases)

    def test_invalid_deferred_request_is_not_hidden_by_worker_limit(self):
        cases = requests(); cases[3]['runtime_fingerprint'] = 'not-a-hash'
        with self.assertRaisesRegex(ValueError, 'request_hash'):
            self.plan(cases=cases)

    def test_limits_are_strict_integers_and_profile_cannot_enable_execution(self):
        for field, value in [('maximum_workers',4), ('native_memory_bytes',True),
             ('worker_tree_memory_bytes',4*GIB), ('minimum_free_memory_bytes',0),
             ('execution_enabled',True), ('native_memory_bytes',float('inf'))]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                profile = deepcopy(PROFILE); profile[field] = value
                self.plan(profile=profile)

    def test_source_cannot_overlap_mutable_directories(self):
        cases = requests(); cases[0]['source_directory'] = cases[0]['runtime_directory']
        with self.assertRaisesRegex(ValueError, 'source_runtime_output_overlap'):
            self.plan(cases=cases)

    def test_other_workers_source_cannot_be_a_mutable_directory(self):
        cases = requests(); cases[1]['source_directory'] = cases[0]['runtime_directory']
        with self.assertRaisesRegex(ValueError, 'cross_worker_source_overlap'):
            self.plan(cases=cases)

    def test_output_is_detached_and_has_no_execution_or_reservation_claim(self):
        profile = deepcopy(PROFILE); observed = observation(); cases = requests()
        result = plan_group(profile, observed, cases)
        profile['maximum_workers'] = 99; observed['free_disk_bytes'] = 0; cases[0]['case_id'] = 'changed'
        self.assertEqual(result['profile']['maximum_workers'], 3)
        self.assertEqual(result['selected'][0]['case_id'], 'case_0')
        for field in ('execution_authorized','resources_reserved','actual_path_aliases_checked','kernel_job_limits_checked'):
            self.assertIs(result[field], False)
        self.assertEqual(result['processes_started'], 0)
        self.assertEqual(json.loads(json.dumps(result)), result)


if __name__ == '__main__':
    unittest.main()
