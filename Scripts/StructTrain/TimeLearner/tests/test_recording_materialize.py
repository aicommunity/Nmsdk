import json
from pathlib import Path
import tempfile
import unittest
from ..recording_materialize import materialize
from ..recording_policy import _signed
from . import test_recording_audit


class RecordingMaterializeTest(unittest.TestCase):
    def fixture(self,root):
        execution=_signed(test_recording_audit.RecordingAuditTest().fixture(root,'nested/trial.json'))
        (root/'execution.json').write_text(json.dumps(execution));return execution

    def test_explicit_member_tree_and_full_transport_copy_keep_exact_bytes(self):
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);root=base/'source';root.mkdir();execution=self.fixture(root)
            result=materialize(root,base/'members',maximum_bytes=18)
            self.assertEqual(result['files'],1);self.assertEqual(result['bytes'],18)
            self.assertEqual((base/'members/nested/trial.json').read_bytes(),b'{"precise":1.00}\r\n')
            self.assertFalse((base/'members/recording.nmrec').exists())
            receipt=json.loads(Path(result['receipt']).read_bytes())
            self.assertTrue(receipt['closed']);self.assertFalse(receipt['native_execution'])
            self.assertEqual(receipt['source_execution_sha256'],execution['sha256'])
            copy=materialize(root,base/'transport',maximum_bytes=1024**2,include_files=True)
            self.assertEqual(copy['files'],len(execution['artifacts'])+1)
            self.assertEqual((base/'transport/recording.nmrec').read_bytes(),(root/'recording.nmrec').read_bytes())
            self.assertEqual((base/'transport/execution.json').read_bytes(),(root/'execution.json').read_bytes())
            self.assertFalse((root/'nested').exists())

    def test_budget_existing_output_and_corrupt_source_refuse_before_output(self):
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);root=base/'source';root.mkdir();self.fixture(root)
            out=base/'output'
            with self.assertRaisesRegex(ValueError,'byte_budget'):materialize(root,out,maximum_bytes=15)
            self.assertFalse(out.exists())
            with self.assertRaisesRegex(ValueError,'output_scope'):materialize(root,root/'export',maximum_bytes=1024**2)
            self.assertFalse((root/'export').exists())
            out.mkdir();(out/'keep').write_bytes(b'old')
            with self.assertRaisesRegex(ValueError,'output_exists'):materialize(root,out,maximum_bytes=1024**2)
            self.assertEqual((out/'keep').read_bytes(),b'old')
            (root/'recording.nmrec').write_bytes(b'corrupt')
            with self.assertRaises(ValueError):materialize(root,base/'bad',maximum_bytes=1024**2)
            self.assertFalse((base/'bad').exists())


if __name__=='__main__':unittest.main()
