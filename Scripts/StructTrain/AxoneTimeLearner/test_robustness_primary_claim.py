"""Real temporary filesystem claims and retained byte packages; no Native."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_primary_claim as p
from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as bundle
from main_capacity import record

ROOT = 'a'*40
ATTEMPT = 'p7e-unit-metadata-only-01'


def fixture():
    ref = lambda digit: {'workspace_path': 'Bin/unit-'+digit+'.json', 'bytes': 123, 'sha256': digit*64}
    condition = {'kind': 'axone_robustness_window_batch_configuration', 'schema_version': 1,
        'runtime_execution_allowed': True, 'id': 'span25_uniform_managed__batch000',
        'model_id': 'span25_uniform_managed', 'batch_id': 'batch000',
        'data_root': r'E:\Nmsdk-AxoneTimeLearner-Data', 'parent_binding_record': ref('1'),
        'corpus_record': ref('2'), 'plan_record': ref('3'), 'batch_source_record': ref('4'),
        'group_indices': [0, 1], 'samples': 10, 'root_windows': 2}
    binding = {'kind': 'axone_robustness_frozen_parent_binding', 'schema_version': 1,
        'model_id': condition['model_id'], 'source_family': 'P5', 'span_ms': 25,
        'classifier_accepted_before_test': True,
        'evaluation_native_pointer': {'manifest_sha256': '5'*64},
        'evaluation_archive': {'raw_bytes': 456, 'raw_sha256': '6'*64},
        'pre_test_lock': {'raw_bytes': 78, 'raw_sha256': '7'*64}}
    return condition, binding


def write(path, value):
    path.write_text(json.dumps(value), encoding='utf-8')


def retained_gate(folder, claim, name='P7_primary_claim'):
    folder.mkdir()
    pack = folder/'external-inputs.bundle.json'
    declared = bundle.create([{'name': name, 'path': str(claim), **record(claim)}], pack)
    proof = bundle.verify(pack)
    for n in ('input-bundle-before.json', 'input-bundle-after.json'):
        write(folder/n, proof)
    write(folder/'gate-specification.json', {'data_inputs': [declared]})
    native = folder/'native-gate';(native/'native-inputs').mkdir(parents=True)
    (native/'native-inputs/exact_input_bundle').write_bytes(pack.read_bytes())
    write(native/'data-inputs-after.json', {'source_bytes_unchanged': True,
        'staged_bytes_unchanged': True, 'native_execution_attested': False,
        'descriptor': {'roles': {'input0': {'source_path': str(pack), 'staged_name': 'exact_input_bundle',
                                           **record(pack)}}}})


class Claims(unittest.TestCase):
    def setUp(self):
        self.condition, self.binding = fixture()

    def test_digest_is_deterministic_for_reordered_JSON_keys(self):
        self.assertEqual(p.identity(self.condition, self.binding),
                         p.identity(dict(reversed(list(self.condition.items()))), self.binding))

    def test_source_resource_and_pointer_metadata_cannot_release_identity(self):
        changed = dict(self.condition, binding_source_root_commit='b'*40,
            binding_source_bin_commit='c'*40, source_condition_record={'sha256': 'f'*64},
            execution_limits={'maximum_memory_bytes': 123}, capacity_policy={'changed': True},
            external_data_inputs=[], resource_profile='different', archive_id='metadata-only')
        changed['parent_binding_record'] = {'workspace_path': 'Bin/new-pointer.json', 'sha256': 'f'*64, 'bytes': 999}
        self.assertEqual(p.identity(self.condition, self.binding), p.identity(changed, self.binding))

    def test_analysis_only_reseal_does_not_change_frozen_model(self):
        b = deepcopy(self.binding);b['evaluation_analysis_pointer'] = {'manifest_sha256': 'f'*64}
        self.assertEqual(p.identity(self.condition, self.binding), p.identity(self.condition, b))

    def test_parent_archive_lock_or_native_change_has_distinct_identity(self):
        original = p.identity(self.condition, self.binding)[0]
        for field, key in [('evaluation_archive','raw_sha256'), ('pre_test_lock','raw_sha256'),
                           ('evaluation_native_pointer','manifest_sha256')]:
            b = deepcopy(self.binding);b[field][key] = 'f'*64
            self.assertNotEqual(original, p.identity(self.condition, b)[0])

    def test_corpus_plan_or_partition_change_has_distinct_identity(self):
        original = p.identity(self.condition, self.binding)[0]
        for key in ('corpus_record', 'plan_record', 'batch_source_record'):
            c = deepcopy(self.condition);c[key]['sha256'] = 'f'*64
            self.assertNotEqual(original, p.identity(c, self.binding)[0])

    def test_positive_and_negative_classifier_roles_are_both_claimed(self):
        b = dict(self.binding, classifier_accepted_before_test=False)
        self.assertNotEqual(p.identity(self.condition, self.binding)[0], p.identity(self.condition, b)[0])

    def test_unknown_scientific_field_is_not_silently_discarded(self):
        with self.assertRaisesRegex(ValueError, 'condition_schema'):
            p.identity(dict(self.condition, undeclared_factor=1), self.binding)

    def test_boolean_or_duplicate_group_indices_are_rejected(self):
        for indices in ([True], [0, 0]):
            with self.assertRaisesRegex(ValueError, 'batch_inventory'):
                p.identity(dict(self.condition, group_indices=indices), self.binding)

    def test_bad_parent_digest_and_unknown_batch_are_rejected(self):
        b = deepcopy(self.binding);b['evaluation_archive']['raw_sha256'] = 'invalid'
        with self.assertRaisesRegex(ValueError, 'digest'):p.identity(self.condition, b)
        c = dict(self.condition, id='span25_uniform_managed__batch054', batch_id='batch054')
        with self.assertRaisesRegex(ValueError, 'condition_id'):p.identity(c, self.binding)

    def test_real_claim_round_trip_and_wrong_dispatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = p.acquire(d, self.condition, self.binding, ROOT, ATTEMPT)
            self.assertEqual(path, p.existing(d, self.condition, self.binding, ROOT, ATTEMPT))
            for root, attempt in [('b'*40, ATTEMPT), (ROOT, 'p7e-other-attempt-01')]:
                with self.assertRaisesRegex(ValueError, 'different_attempt'):
                    p.existing(d, self.condition, self.binding, root, attempt)

    def test_changed_root_cannot_acquire_a_second_primary(self):
        with tempfile.TemporaryDirectory() as d:
            p.acquire(d, self.condition, self.binding, ROOT, ATTEMPT)
            with self.assertRaisesRegex(ValueError, 'already_claimed_no_retry'):
                p.acquire(d, self.condition, self.binding, 'b'*40, 'p7e-other-root-01')

    def test_real_concurrent_mkdir_has_exactly_one_winner(self):
        with tempfile.TemporaryDirectory() as d:
            def attempt(i):
                try:
                    p.acquire(d, self.condition, self.binding, ROOT, 'p7e-race-'+str(i))
                    return True
                except ValueError as error:
                    self.assertEqual(str(error), 'P7_primary_already_claimed_no_retry')
                    return False
            with ThreadPoolExecutor(max_workers=10) as pool:
                self.assertEqual(sum(pool.map(attempt, range(10))), 1)

    def test_partial_claim_is_not_released_after_writer_failure(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(p.os, 'fsync', side_effect=OSError('unit write failure')):
                with self.assertRaises(OSError):p.acquire(d, self.condition, self.binding, ROOT, ATTEMPT)
            with self.assertRaisesRegex(ValueError, 'already_claimed_no_retry'):
                p.acquire(d, self.condition, self.binding, ROOT, ATTEMPT)

    def test_empty_claim_directory_remains_claimed(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/p.identity(self.condition, self.binding)[0]).mkdir()
            with self.assertRaisesRegex(ValueError, 'already_claimed_no_retry'):
                p.acquire(d, self.condition, self.binding, ROOT, ATTEMPT)

    def test_tampered_owner_or_release_policy_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = p.acquire(d, self.condition, self.binding, ROOT, ATTEMPT)
            original = json.loads(path.read_bytes())
            for change in ({'owner_pid_at_claim': True}, {'expiry_releases_claim': True},
                           {'metadata_change_releases_claim': True}):
                with self.assertRaises(ValueError):
                    p.validate(dict(original, **change), self.condition, self.binding, ROOT, ATTEMPT)

    def test_retained_claim_is_readable_after_original_registry_file_is_gone(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d);registry = root/'registry';registry.mkdir()
            path = p.acquire(registry, self.condition, self.binding, ROOT, ATTEMPT)
            gate = root/'gate';retained_gate(gate, path)
            path.unlink()  # Only this test's temporary file; no production registry is used.
            result = p.archived(gate, self.condition, self.binding, ROOT, ATTEMPT)
            self.assertFalse(result['live_registry_required_for_readback'])

    def test_retained_claim_from_other_case_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d);registry = root/'registry';registry.mkdir()
            path = p.acquire(registry, self.condition, self.binding, ROOT, ATTEMPT)
            gate = root/'gate';retained_gate(gate, path)
            c = dict(self.condition, id='span25_uniform_managed__batch001', batch_id='batch001')
            with self.assertRaisesRegex(ValueError, 'different_attempt'):
                p.archived(gate, c, self.binding, ROOT, ATTEMPT)

    def test_retained_wrong_member_and_changed_staged_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d);registry = root/'registry';registry.mkdir()
            path = p.acquire(registry, self.condition, self.binding, ROOT, ATTEMPT)
            gate = root/'gate';retained_gate(gate, path, 'unrelated_member')
            with self.assertRaisesRegex(ValueError, 'archived_member_missing'):
                p.archived(gate, self.condition, self.binding, ROOT, ATTEMPT)
            (gate/'native-gate/native-inputs/exact_input_bundle').write_bytes(b'changed')
            with self.assertRaisesRegex(RuntimeError, 'staged_bytes_changed'):
                p.archived(gate, self.condition, self.binding, ROOT, ATTEMPT)


if __name__ == '__main__':
    unittest.main()
