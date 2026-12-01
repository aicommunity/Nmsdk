"""Server-only manifest-reference fixtures; no model execution or admission."""
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as g


class ExecutionParent(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.data=Path(self.tmp.name)
    def pointer(self,number,digest,positive=True,root=g.TEN_ROOT):
        name='native-group-control-'+root[:8]+'-execution-'+number
        path=self.data/'Seals'/name/'pointer.archive.json';path.parent.mkdir(parents=True)
        value=dict(manifest={'sha256':digest},attempt_relative='Experiments/'+name,
            manifest_relative='Seals/'+name+'/manifest.json',status=dict(role='analysis',analysis_complete=positive))
        path.write_text(json.dumps(value));return path
    def test_selects_referenced_second_execution_and_preserves_negative_first(self):
        old=self.pointer('01','a'*64,False);before=old.read_bytes();expected=self.pointer('02','b'*64)
        self.assertEqual(g.execution_parent_path(self.data,{'execution_manifest_sha256':'b'*64}),expected)
        self.assertEqual(old.read_bytes(),before)
    def test_green_but_unreferenced_parent_is_not_accepted(self):
        self.pointer('01','a'*64)
        with self.assertRaisesRegex(RuntimeError,'unique_referenced'):g.execution_parent_path(self.data,{'execution_manifest_sha256':'b'*64})
    def test_duplicate_reference_is_ambiguous(self):
        self.pointer('01','a'*64);self.pointer('02','a'*64)
        with self.assertRaisesRegex(RuntimeError,'unique_referenced'):g.execution_parent_path(self.data,{'execution_manifest_sha256':'a'*64})
    def test_negative_referenced_parent_is_rejected(self):
        self.pointer('01','a'*64,False)
        with self.assertRaisesRegex(RuntimeError,'parent_scope'):g.execution_parent_path(self.data,{'execution_manifest_sha256':'a'*64})
    def test_foreign_source_prefix_is_rejected(self):
        self.pointer('01','a'*64,root='b'*40)
        with self.assertRaisesRegex(RuntimeError,'unique_referenced'):g.execution_parent_path(self.data,{'execution_manifest_sha256':'a'*64})
    def test_missing_digest_cannot_choose_latest(self):
        self.pointer('02','a'*64)
        with self.assertRaisesRegex(RuntimeError,'parent_digest'):g.execution_parent_path(self.data,{})
    def test_pointer_cannot_redirect_to_another_attempt(self):
        p=self.pointer('02','a'*64);v=json.loads(p.read_bytes());v['attempt_relative']='Experiments/foreign';p.write_text(json.dumps(v))
        with self.assertRaisesRegex(RuntimeError,'parent_scope'):g.execution_parent_path(self.data,{'execution_manifest_sha256':'a'*64})
    def test_boolean_source_root_is_refused(self):
        with self.assertRaisesRegex(RuntimeError,'parent_root'):g.execution_parent_path(self.data,{'execution_manifest_sha256':'a'*64},control_root_commit=True)


if __name__=='__main__':unittest.main(verbosity=2)
