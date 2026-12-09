"""New64-member cases on .15, including the actual failed P7 declaration set."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import p7_input_bundle_capacity as capacity

BASE_RAW=None
ACTUAL_ROWS=None
OUTPUT_ROOT=None


class InputCapacity(unittest.TestCase):
    def setUp(self):
        if BASE_RAW is None or ACTUAL_ROWS is None or OUTPUT_ROOT is None:
            raise RuntimeError('actual_server15_context_required')
        self.b=capacity.module(BASE_RAW)
        self.temp=tempfile.TemporaryDirectory(prefix='capacity64-',dir=OUTPUT_ROOT)
        self.root=Path(self.temp.name).resolve(strict=True)
        self.bundle=self.root/'exact-inputs.json'

    def tearDown(self):self.temp.cleanup()

    def fixture(self,count):
        rows=[]
        for i in range(count):
            path=self.root/('member-'+str(i)+'.dat');raw=bytes((i%256,0,255,13,10))
            path.write_bytes(raw)
            rows.append(dict(name='member_'+str(i),path=str(path),bytes=len(raw),
                             sha256=hashlib.sha256(raw).hexdigest()))
        return rows

    def test_only_the_member_constant_changes_in_the_full_original_ast(self):
        before=ast.parse(BASE_RAW.replace(b'\r\n',b'\n'))
        after=capacity.transformed(BASE_RAW)
        target=next(n for n in after.body if isinstance(n,ast.Assign) and
                    [ast.unparse(t) for t in n.targets]==['MAXIMUM_MEMBERS'])
        target.value=ast.Constant(value=32)
        self.assertEqual(ast.dump(before,include_attributes=False),ast.dump(after,include_attributes=False))

    def test_original32_rejects_the_real46_without_changing_original_module(self):
        from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as original
        self.assertEqual(original.MAXIMUM_MEMBERS,32)
        self.assertEqual(len(ACTUAL_ROWS),46)
        with self.assertRaisesRegex(RuntimeError,'input_bundle_declarations'):
            original.validate_rows(ACTUAL_ROWS)
        self.b.validate_rows(ACTUAL_ROWS)
        self.assertEqual(original.MAXIMUM_MEMBERS,32)

    def test_real46_round_trip_preserves_every_original_declaration_and_byte(self):
        outer=self.b.create(ACTUAL_ROWS,self.bundle)
        proof=self.b.verify(self.bundle,expected_rows=ACTUAL_ROWS)
        self.assertEqual(proof['members'],46)
        self.assertEqual(proof['total_source_bytes'],sum(r['bytes'] for r in ACTUAL_ROWS))
        self.assertTrue(proof['original_sources_rechecked'])
        from Scripts.StructTrain.TimeLearner.native_gate_inputs import valid_windows_declarations
        self.assertTrue(valid_windows_declarations([outer]))
        self.assertFalse(valid_windows_declarations(ACTUAL_ROWS))
        self.assertFalse(proof['native_execution_attested'])
        value=json.loads(self.bundle.read_bytes())
        self.assertEqual([m['declaration'] for m in value['members']],ACTUAL_ROWS)

    def test_all64_members_are_retained_and_65_is_rejected_before_io(self):
        rows=self.fixture(64);self.b.create(rows,self.bundle)
        self.assertEqual(self.b.verify(self.bundle,expected_rows=rows)['members'],64)
        with self.assertRaisesRegex(RuntimeError,'input_bundle_declarations'):
            self.b.validate_rows([*rows,dict(rows[0],name='extra',path=str(self.root/'missing'))])

    def test_total32MiB_limit_is_unchanged_and_checked_before_reading(self):
        rows=self.fixture(64)
        for row in rows:row.update(bytes=1024**2,path=row['path']+'.missing')
        with self.assertRaisesRegex(RuntimeError,'input_bundle_source_size_budget'):
            self.b.create(rows,self.bundle)
        self.assertFalse(self.bundle.exists())
        self.assertEqual(self.b.MAXIMUM_BUNDLE_BYTES,64*1024**2)

    def test_case_insensitive_duplicate_names_and_paths_still_fail(self):
        rows=self.fixture(46)
        for field in ('name','path'):
            altered=deepcopy(rows);altered[45][field]=altered[0][field].upper()
            with self.assertRaisesRegex(RuntimeError,'input_bundle_duplicate_member'):
                self.b.validate_rows(altered)

    def test_changed_original_and_wrong_expected_roster_still_fail(self):
        rows=self.fixture(46);self.b.create(rows,self.bundle)
        with self.assertRaisesRegex(RuntimeError,'input_bundle_expected_members_changed'):
            self.b.verify(self.bundle,expected_rows=rows[:-1])
        Path(rows[-1]['path']).write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError,'input_bundle_source_changed'):
            self.b.verify(self.bundle,expected_rows=rows)

    def test_packed_payload_corruption_still_fails_without_original_files(self):
        rows=self.fixture(46);self.b.create(rows,self.bundle)
        value=json.loads(self.bundle.read_bytes());value['members'][-1]['base64']='YWJj'
        self.bundle.write_bytes(json.dumps(value).encode())
        with self.assertRaisesRegex(RuntimeError,'input_bundle_member_bytes_changed'):
            self.b.verify(self.bundle,expected_rows=rows,verify_originals=False)

    def test_bad_windows_name_boolean_size_and_source_hash_are_rejected(self):
        rows=self.fixture(46)
        for change in (dict(name='CON'),dict(bytes=True),dict(sha256='wrong')):
            altered=deepcopy(rows);altered[-1].update(change)
            with self.assertRaisesRegex(RuntimeError,'input_bundle_declarations'):
                self.b.create(altered,self.bundle)
        self.assertFalse(self.bundle.exists())

    def test_changed_base_source_is_rejected_before_execution(self):
        with self.assertRaisesRegex(ValueError,'P7_input_capacity_base_source_changed'):
            capacity.module(BASE_RAW+b'\n')

    def test_ordered_scope_changes_when_a_real_declaration_changes(self):
        scope=capacity.declaration_scope(ACTUAL_ROWS)
        changed=deepcopy(ACTUAL_ROWS);changed[-1]['sha256']='0'*64
        self.assertNotEqual(scope['ordered_declarations_sha256'],
                            capacity.declaration_scope(changed)['ordered_declarations_sha256'])
        self.assertFalse(scope['native_execution_attested'])
        self.assertFalse(scope['scientific_execution_authorized'])
