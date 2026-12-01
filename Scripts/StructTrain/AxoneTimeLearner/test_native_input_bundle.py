"""Exact-byte metadata fixtures on .15; no neural model or fake execution proof."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as b
from Scripts.StructTrain.TimeLearner.native_gate_inputs import (valid_windows_declarations,
    capture_inputs, stage_inputs, verify_inputs)


class InputBundle(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper() != 'AQUA3060':
            raise RuntimeError('server15_only')
        base = Path(os.environ['AXONE_INPUT_BUNDLE_TEST_ROOT']).resolve(strict=True)
        self.temp = tempfile.TemporaryDirectory(prefix='input-bundle-', dir=base)
        self.root = Path(self.temp.name).resolve(strict=True)
        self.path = self.root/'inputs.json'
        self.rows = []
        for i in range(14):
            p = self.root/('member-'+str(i)+'.dat'); raw = bytes([i, 0, 255, 13, 10])
            p.write_bytes(raw)
            self.rows.append({'name': 'member_'+str(i), 'path': str(p), 'bytes': len(raw),
                              'sha256': hashlib.sha256(raw).hexdigest()})

    def tearDown(self):
        self.temp.cleanup()

    def make(self, rows=None):
        return b.create(self.rows if rows is None else rows, self.path)

    def mutate(self, fn):
        value = json.loads(self.path.read_bytes()); fn(value)
        self.path.write_text(json.dumps(value), encoding='utf-8')

    def test_nine_inputs_fit_existing_eight_role_gate_as_one_exact_bundle(self):
        rows = self.rows[:9]
        self.assertFalse(valid_windows_declarations(rows))
        self.assertTrue(valid_windows_declarations([self.make(rows)]))
        self.assertEqual(b.verify(self.path, expected_rows=rows)['members'], 9)

    def test_fourteen_group_and_phase_members_preserve_every_binary_byte(self):
        self.make(); value = b.verify(self.path, expected_rows=self.rows)
        self.assertEqual(value['total_source_bytes'], 70)
        self.assertTrue(value['original_sources_rechecked'])
        self.assertFalse(value['native_execution_attested'])

    def test_changed_original_after_capture_is_rejected(self):
        self.make(); Path(self.rows[0]['path']).write_bytes(b'other')
        with self.assertRaisesRegex(RuntimeError, 'source_changed'): b.verify(self.path)

    def test_wrong_declared_hash_before_capture_leaves_no_bundle(self):
        self.rows[0]['sha256'] = '0'*64
        with self.assertRaisesRegex(RuntimeError, 'source_changed'): self.make()
        self.assertFalse(self.path.exists())

    def test_changed_packed_binary_is_rejected(self):
        self.make(); self.mutate(lambda v: v['members'][0].update(base64='YWJj'))
        with self.assertRaisesRegex(RuntimeError, 'member_bytes_changed'): b.verify(self.path)

    def test_noncanonical_base64_is_rejected(self):
        self.make(); self.mutate(lambda v: v['members'][0].update(base64='!!!!'))
        with self.assertRaisesRegex(RuntimeError, 'base64_invalid'): b.verify(self.path)

    def test_case_insensitive_names_cannot_alias(self):
        self.rows[1]['name'] = self.rows[0]['name'].upper()
        with self.assertRaisesRegex(RuntimeError, 'duplicate_member'): self.make()

    def test_case_insensitive_windows_paths_cannot_alias(self):
        self.rows[1]['path'] = self.rows[0]['path'].upper()
        with self.assertRaisesRegex(RuntimeError, 'duplicate_member'): self.make()

    def test_boolean_size_is_not_an_integer_quantity(self):
        self.rows[0]['bytes'] = True
        with self.assertRaisesRegex(RuntimeError, 'declarations'): self.make()

    def test_total_budget_checked_before_reading_any_source(self):
        for row in self.rows: row['bytes'] = 3*1024**2; row['path'] += '.missing'
        with self.assertRaisesRegex(RuntimeError, 'source_size_budget'): self.make()
        self.assertFalse(self.path.exists())

    def test_member_count_is_bounded_before_io(self):
        with self.assertRaisesRegex(RuntimeError, 'declarations'): self.make([{}]*33)

    def test_destination_cannot_be_reused(self):
        self.make()
        with self.assertRaisesRegex(RuntimeError, 'fresh_destination'): self.make()

    def test_staged_copy_can_be_verified_after_originals_are_unavailable(self):
        self.make(); Path(self.rows[0]['path']).unlink()
        proof = b.verify(self.path, expected_rows=self.rows, verify_originals=False)
        self.assertTrue(proof['packed_member_bytes_verified'])
        self.assertFalse(proof['original_sources_rechecked'])

    def test_expected_source_manifest_cannot_be_substituted(self):
        self.make(); changed = deepcopy(self.rows); changed[0]['sha256'] = '0'*64
        with self.assertRaisesRegex(RuntimeError, 'expected_members_changed'):
            b.verify(self.path, expected_rows=changed)

    def test_execution_authority_cannot_be_inserted_in_metadata(self):
        self.make(); self.mutate(lambda v: v.update(native_execution_attested=True))
        with self.assertRaisesRegex(RuntimeError, 'schema'): b.verify(self.path)

    def test_unlisted_fields_cannot_bypass_schema(self):
        self.make(); self.mutate(lambda v: v.update(extra='unlisted'))
        with self.assertRaisesRegex(RuntimeError, 'schema'): b.verify(self.path)

    def test_duplicate_json_keys_are_rejected(self):
        self.make(); self.path.write_bytes(self.path.read_bytes().replace(b'{', b'{"kind":"duplicate",', 1))
        with self.assertRaises(ValueError): b.verify(self.path)

    def test_empty_manifest_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, 'declarations'): self.make([])

    def gate_fixture(self):
        self.path = self.root/'external-inputs.bundle.json'
        row = self.make(); job = self.root/'native-gate'; job.mkdir()
        captured = capture_inputs([row], job); stage_inputs(captured, job)
        def write(p, value): p.write_text(json.dumps(value), encoding='utf-8')
        proof = b.verify(self.path)
        write(self.root/'input-bundle-before.json', proof); write(self.root/'input-bundle-after.json', proof)
        write(self.root/'gate-specification.json', {'data_inputs': [row]})
        write(job/'data-inputs-after.json', verify_inputs(captured, job))

    def test_existing_native_stager_captures_bundle_with_all_fourteen_members(self):
        self.gate_fixture()
        proof = b.verify_gate(self.root)
        self.assertEqual(proof['members'], 14); self.assertTrue(proof['staged_copy_equal'])
        self.assertFalse(proof['native_execution_attested'])

    def test_reader_rejects_changed_staged_bundle(self):
        self.gate_fixture()
        (self.root/'native-gate/native-inputs/exact_input_bundle').write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError, 'staged_bytes_changed'): b.verify_gate(self.root)

    def test_reader_rejects_missing_execution_recheck(self):
        self.gate_fixture()
        p = self.root/'input-bundle-after.json'; value = json.loads(p.read_bytes())
        value['original_sources_rechecked'] = False; p.write_text(json.dumps(value))
        with self.assertRaisesRegex(RuntimeError, 'execution_checks_changed'): b.verify_gate(self.root)


if __name__ == '__main__': unittest.main()
