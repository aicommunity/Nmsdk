"""Server-only semantic/claim checks; fixtures cannot authorize numerical runs."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import conduction_runtime as r
from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as c
from Scripts.StructTrain.AxoneTimeLearner import conduction_group_admission as g

class ConductionRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.root=Path(os.environ['AXONE_CONDUCTION_SOURCE_ROOT']).resolve(strict=True)
        cls.rows=r.e.cases(cls.root)
        cls.trees={'Libraries/Nmsdk-PulseLib':'a'*40,'Rdk':'b'*40}

    def setUp(self):
        self.row=deepcopy(self.rows[0]);self.ref=dict(workspace_path=r.e.DIRECTORY+'cases/'+self.row['id']+'.json',
            canonical_lf_bytes=1,canonical_lf_sha256='0'*64)
        self.value=r.compose(self.row,self.ref,'a'*40,Path(r'E:\fixture'),{'fixture':True},{'fixture':True},{'fixture':True})
        self.recipe=dict(kind=r.CONTRACT,protocol_id=r.PROTOCOL_ID,runtime_execution_allowed=True,
            expected_test_ids=[r.e.PREFIX+v['id'] for v in self.rows],bound_condition_ids=[v['id'] for v in self.rows])

    def check(self):r.condition_valid(self.recipe,self.value,r.e.PREFIX+self.row['id'],r.control.GIB,1800)
    def ident(self,condition=None,trees=None,cpp='c'*64):return c.identity(condition or self.row,trees or self.trees,cpp)[0]

    def test_exact_scientific_projection(self):self.assertEqual(r.source_projection(self.value),self.row)
    def test_explicit_one_gib_profile(self):self.check();self.assertFalse(self.value['classification_evaluated'])
    def test_scientific_change_is_not_removed_as_metadata(self):
        self.value['delay_s']+=.001;self.assertNotEqual(r.source_projection(self.value),self.row)
    def test_forecast_does_not_claim_measured_resource_use(self):self.assertFalse(self.value['execution_limits']['forecast_is_measurement_of_current_condition'])
    def test_non_declared_memory_profile_rejected(self):
        self.value['execution_limits']['maximum_memory_bytes']*=2
        with self.assertRaisesRegex(RuntimeError,'explicit_limits'):self.check()
    def test_missing_group_mode_rejected(self):
        self.value['execution_mode']='serial'
        with self.assertRaisesRegex(RuntimeError,'explicit_limits'):self.check()
    def test_boolean_binding_version_rejected(self):
        self.value['binding_version']=True
        with self.assertRaisesRegex(RuntimeError,'explicit_limits'):self.check()
    def test_unbound_case_rejected(self):
        self.recipe['bound_condition_ids']=[]
        with self.assertRaises(ValueError):self.check()
    def test_source_protocol_cannot_authorize_runtime(self):
        self.recipe['kind']='axone_conduction_operating_envelope_contract'
        with self.assertRaisesRegex(RuntimeError,'runtime_recipe'):self.check()
    def test_all_468_fit_46_tens_and_one_eight_without_fillers(self):
        ids=sorted(v['id'] for v in self.rows);groups=[ids[i:i+10] for i in range(0,len(ids),10)]
        self.assertEqual([len(v) for v in groups],[10]*46+[8])
        for batch in groups:g.batch_valid(self.recipe,batch)
    def test_cross_batch_mix_refused(self):
        ids=sorted(self.recipe['bound_condition_ids'])
        with self.assertRaisesRegex(RuntimeError,'declared_batch'):g.batch_valid(self.recipe,ids[1:11])
    def test_duplicate_case_cannot_fill_slot(self):
        ids=sorted(self.recipe['bound_condition_ids'])[:10];ids[-1]=ids[0]
        with self.assertRaisesRegex(RuntimeError,'declared_batch'):g.batch_valid(self.recipe,ids)
    def test_undeclared_smaller_batch_refused(self):
        with self.assertRaisesRegex(RuntimeError,'declared_batch'):g.batch_valid(self.recipe,sorted(self.recipe['bound_condition_ids'])[:8])
    def test_cold_repeats_are_distinct_primary_conditions(self):
        self.assertNotEqual(self.ident(self.rows[0]),self.ident(self.rows[1]))
    def test_metadata_pointer_change_does_not_release_primary(self):
        row=deepcopy(self.row);row['historical_source_record']={'new_metadata_commit':True}
        self.assertEqual(self.ident(),self.ident(row))
    def test_actual_library_tree_change_changes_implementation(self):
        trees=dict(self.trees,Rdk='d'*40);self.assertNotEqual(self.ident(),self.ident(trees=trees))
    def test_actual_cpp_change_changes_implementation(self):self.assertNotEqual(self.ident(),self.ident(cpp='d'*64))
    def test_actual_delay_change_changes_condition(self):
        row=deepcopy(self.row);row['delay_s']+=.001;self.assertNotEqual(self.ident(),self.ident(row))
    def test_parameter_profile_change_is_a_new_condition(self):
        row=deepcopy(self.row);row['profile_input_record']['canonical_lf_sha256']='d'*64
        self.assertNotEqual(self.ident(),self.ident(row))
    def test_boolean_repeat_cannot_alias_zero(self):
        row=deepcopy(self.row);row['cold_repeat_index']=False
        with self.assertRaisesRegex(ValueError,'claim_condition'):self.ident(row)
    def test_primary_cannot_be_reacquired_after_metadata_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=c.acquire(tmp,self.row,self.trees,'c'*64,'a'*40,'p1-test-01')
            self.assertEqual(p,c.existing(tmp,self.row,self.trees,'c'*64,'a'*40,'p1-test-01'))
            with self.assertRaisesRegex(ValueError,'already_claimed'):c.acquire(tmp,self.row,self.trees,'c'*64,'b'*40,'p1-test-02')
    def test_claim_from_another_attempt_cannot_be_borrowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            c.acquire(tmp,self.row,self.trees,'c'*64,'a'*40,'p1-test-01')
            with self.assertRaisesRegex(ValueError,'claim_changed'):c.existing(tmp,self.row,self.trees,'c'*64,'a'*40,'p1-test-02')
    def test_modified_claim_cannot_be_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=c.acquire(tmp,self.row,self.trees,'c'*64,'a'*40,'p1-test-01');v=json.loads(p.read_bytes())
            v['expiry_releases_claim']=True;p.write_text(json.dumps(v))
            with self.assertRaisesRegex(ValueError,'claim_changed'):c.existing(tmp,self.row,self.trees,'c'*64,'a'*40,'p1-test-01')

if __name__=='__main__':unittest.main()
