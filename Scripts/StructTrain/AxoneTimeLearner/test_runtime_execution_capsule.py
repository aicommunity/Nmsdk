"""Server-only filesystem fixtures; no executable or model is launched."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_execution_capsule as c


class RuntimeCapsule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.data=Path(self.tmp.name)
        self.source=self.data/'Runtime/full';self.source.mkdir(parents=True)
        self.destination=self.data/'Runtime/execution';self.evidence=self.data/'Experiments/capsule/capsule.json'
        for n in c.POLICY['required_files']+['core.lib','symbols.PDB','export.exp','link.ilk','plugins/extra.dll','unknown.dat']:
            p=self.source/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(('fixture:'+n).encode())
    def create(self):return c.create(self.source,self.destination,self.evidence,self.data,deepcopy(c.POLICY),11)
    def test_retains_every_other_file_and_relative_path(self):
        v=self.create();self.assertEqual(set(v['excluded_files']),{'core.lib','symbols.PDB','export.exp','link.ilk'})
        self.assertIn('plugins/extra.dll',v['execution_inventory']);self.assertIn('unknown.dat',v['execution_inventory'])
    def test_all_retained_bytes_match_the_parent(self):
        v=self.create()
        for n in v['execution_inventory']:self.assertEqual((self.source/n).read_bytes(),(self.destination/n).read_bytes())
    def test_parent_is_unchanged_and_keeps_link_libraries(self):
        before=c.inventory(self.source);self.create();self.assertEqual(c.inventory(self.source),before);self.assertTrue((self.source/'core.lib').is_file())
    def test_existing_execution_is_never_overwritten(self):
        self.create()
        with self.assertRaisesRegex(RuntimeError,'fresh_output'):self.create()
    def test_parent_cannot_be_selected_as_destination(self):
        with self.assertRaisesRegex(RuntimeError,'owned_separate_paths'):c.create(self.source,self.source,self.evidence,self.data,c.POLICY,11)
    def test_nested_destination_is_refused(self):
        with self.assertRaisesRegex(RuntimeError,'owned_separate_paths'):c.create(self.source,self.source/'child',self.evidence,self.data,c.POLICY,11)
    def test_unknown_policy_cannot_drop_dlls(self):
        policy=deepcopy(c.POLICY);policy['excluded_extensions'].append('.dll')
        with self.assertRaisesRegex(RuntimeError,'exact_exclusion_policy'):c.create(self.source,self.destination,self.evidence,self.data,policy,11)
    def test_missing_required_binary_is_refused(self):
        (self.source/'Test_PulseLib_StorageComponents.exe').unlink()
        with self.assertRaisesRegex(RuntimeError,'required_execution_files'):self.create()
    def test_boolean_policy_schema_is_refused(self):
        policy=deepcopy(c.POLICY);policy['schema_version']=True
        with self.assertRaisesRegex(RuntimeError,'exact_exclusion_policy'):c.select(c.inventory(self.source),policy,11)
    def test_copy_count_is_strict_and_bounded(self):
        for n in (False,0,12):
            with self.subTest(n=n),self.assertRaisesRegex(RuntimeError,'copy_count'):c.select(c.inventory(self.source),c.POLICY,n)
    def test_declared_total_copy_capacity_is_enforced(self):
        before=c.inventory(self.source);before['unknown.dat']['bytes']=c.POLICY['maximum_total_runtime_copy_bytes']
        with self.assertRaisesRegex(RuntimeError,'copy_capacity'):c.select(before,c.POLICY,11)
    def test_unmodified_capsule_verifies(self):
        self.create();self.assertTrue(c.verify(self.evidence,self.data)['preparation_complete'])
    def test_changed_dll_is_refused(self):
        self.create();(self.destination/'Qt5Core.dll').write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError,'inventory_changed'):c.verify(self.evidence,self.data)
    def test_changed_parent_is_refused(self):
        self.create();(self.source/'core.lib').write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError,'inventory_changed'):c.verify(self.evidence,self.data)
    def test_added_runtime_file_is_refused(self):
        self.create();(self.destination/'unexpected.dll').write_bytes(b'new')
        with self.assertRaisesRegex(RuntimeError,'inventory_changed'):c.verify(self.evidence,self.data)
    def test_changed_producer_binding_is_refused(self):
        self.create();v=json.loads(self.evidence.read_bytes());v['producer_sha256']='a'*64;self.evidence.write_text(json.dumps(v))
        with self.assertRaisesRegex(RuntimeError,'producer_changed'):c.verify(self.evidence,self.data)
    def test_evidence_does_not_claim_model_execution(self):
        v=self.create();self.assertFalse(v['model_executed']);self.assertTrue(v['native_loaded_file_capture_still_required'])
        self.assertEqual(v['total_execution_copy_bytes'],11*v['execution_bytes'])


if __name__=='__main__':unittest.main(verbosity=2)
