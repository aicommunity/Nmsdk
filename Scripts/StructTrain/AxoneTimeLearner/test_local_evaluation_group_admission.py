"""Server-only P6 profile and permanent-claim tests; no model pass fixtures."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import local_evaluation_group_admission as g
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_claim as claims
from Scripts.StructTrain.AxoneTimeLearner import all_span_local_evaluation as e


class LocalGroupAdmission(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        base=Path(os.environ['AXONE_LOCAL_GROUP_TEST_ROOT']).resolve(strict=True)
        self.temp=tempfile.TemporaryDirectory(prefix='p6-group-unit-',dir=base);self.root=Path(self.temp.name)
        self.case='span25_uniform_managed';self.selected=g.PREFIX+self.case
        self.recipe={'kind':'axone_all_spans_local_m4_evaluation_contract','protocol_id':g.PROTOCOL,
            'runtime_execution_allowed':True,'expected_test_ids':[self.selected],'bound_condition_ids':[self.case]}
        self.config={'kind':e.RUNTIME_KIND,'id':self.case,'runtime_execution_allowed':True,
            'binding_version':3,'group_resource_profile':g.PROFILE,'execution_limits':{
                'maximum_memory_bytes':g.GIB,'maximum_wall_seconds':1800,'maximum_primary_bytes':2*g.GIB,
                'maximum_log_bytes':64*1024**2,'minimum_free_bytes':64*g.GIB,'guard_poll_seconds':1.,
                'resource_rule':'unit-only'},'source_isi_s':[.000520833,.00416667,.00833333,.0125],
            'test_used_for_selection':False,'training_complete':False}
        self.binding={'case_id':self.case,'native_pointer':{'manifest_sha256':'1'*64},'archive':{'raw_sha256':'2'*64}}
    def tearDown(self):self.temp.cleanup()
    def condition(self,**kw):
        return g.condition_valid(self.recipe,self.config,kw.get('selected',self.selected),
            kw.get('memory_bytes',g.GIB),kw.get('wall_seconds',1800))
    def claim(self):return claims.acquire(self.root,self.case,self.binding,'a'*40,'unit-first',g.PROTOCOL)
    def existing(self,**kw):
        return claims.existing(self.root,self.case,kw.get('binding',self.binding),kw.get('root','a'*40),
            kw.get('attempt','unit-first'),kw.get('protocol',g.PROTOCOL))
    def test_explicit_local_profile_is_checked_without_execution(self):self.assertIsNone(self.condition())
    def test_p4_recipe_cannot_borrow_local_scope(self):
        self.recipe['kind']='axone_main_training_contract'
        with self.assertRaisesRegex(RuntimeError,'evaluation_recipe'):self.condition()
    def test_old_local_protocol_cannot_borrow_scope(self):
        self.recipe['protocol_id']='P6-all-spans-local-m4-evaluation-v1'
        with self.assertRaisesRegex(RuntimeError,'evaluation_recipe'):self.condition()
    def test_unbound_source_cannot_run(self):
        self.config['runtime_execution_allowed']=False
        with self.assertRaisesRegex(ValueError,'selection_mismatch'):self.condition()
    def test_undeclared_condition_cannot_run(self):
        self.recipe['bound_condition_ids']=[]
        with self.assertRaisesRegex(ValueError,'not_bound'):self.condition()
    def test_wrong_selected_condition_cannot_run(self):
        with self.assertRaisesRegex(RuntimeError,'evaluation_recipe'):self.condition(selected=self.selected+'x')
    def test_four_gib_is_not_silently_overridden(self):
        self.config['execution_limits']['maximum_memory_bytes']=4*g.GIB
        with self.assertRaisesRegex(RuntimeError,'explicit_resource'):self.condition(memory_bytes=4*g.GIB)
    def test_wrong_profile_is_rejected(self):
        self.config['group_resource_profile']='main-ten-workers-native-1GiB-v1'
        with self.assertRaisesRegex(RuntimeError,'explicit_resource'):self.condition()
    def test_wrong_binding_version_is_rejected(self):
        self.config['binding_version']=2
        with self.assertRaisesRegex(RuntimeError,'explicit_resource'):self.condition()
    def test_changed_wall_limit_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError,'explicit_resource'):self.condition(wall_seconds=1801)
    def test_profile_preserves_science_negative_training_and_permission(self):
        self.config['runtime_execution_allowed']=False;old=deepcopy(self.config)
        value=g.apply_resource_profile(old,{'metadata_fixture_only':True})
        self.assertEqual(self.config,old);self.assertFalse(value['training_complete']);self.assertFalse(value['runtime_execution_allowed'])
        self.assertEqual(e.source_projection(old),e.source_projection(value))
        for key in old['execution_limits']:
            if key not in ('maximum_memory_bytes','resource_rule'):self.assertEqual(value['execution_limits'][key],old['execution_limits'][key])
    def test_profile_does_not_hide_changed_input(self):
        value=g.apply_resource_profile(self.config,{'metadata_fixture_only':True});value['source_isi_s'][0]+=.001
        self.assertNotEqual(e.source_projection(value),e.source_projection(self.config))
    def test_claim_binding_uses_actual_parent_manifest_and_raw_archive(self):
        c=SimpleNamespace(config={'id':self.case},parent={'native':{'pointer':{'manifest':{'sha256':'1'*64}}}},
            entry={'entry':{'archive':{'raw_sha256':'2'*64}}})
        self.assertEqual(g.claim_binding(c),self.binding)
    def test_existing_claim_has_exact_identity(self):self.assertEqual(self.claim(),self.existing())
    def test_changed_source_commit_cannot_reassign_existing_claim(self):
        self.claim()
        with self.assertRaisesRegex(ValueError,'not_the_same_attempt'):self.existing(root='b'*40)
    def test_changed_attempt_cannot_reassign_existing_claim(self):
        self.claim()
        with self.assertRaisesRegex(ValueError,'not_the_same_attempt'):self.existing(attempt='unit-second')
    def test_metadata_change_cannot_acquire_a_second_primary(self):
        self.claim()
        with self.assertRaisesRegex(ValueError,'already_claimed'):
            claims.acquire(self.root,self.case,self.binding,'b'*40,'unit-second',g.PROTOCOL)
    def test_changed_archive_cannot_reuse_claim(self):
        self.claim();binding=deepcopy(self.binding);binding['archive']['raw_sha256']='3'*64
        with self.assertRaisesRegex(ValueError,'registry'):self.existing(binding=binding)
    def test_main_evaluation_protocol_cannot_reuse_local_claim(self):
        self.claim()
        with self.assertRaisesRegex(ValueError,'registry'):self.existing(protocol='P6-main-axone-evaluation-v3')
    def test_mutated_claim_fields_are_rejected(self):
        path=self.claim();original=json.loads(path.read_bytes())
        for field,value in (('schema_version',True),('expiry_releases_claim',True),('metadata_change_releases_claim',True),
            ('owner_pid_at_claim',True),('primary_identity',{}),('claim_key','0'*64)):
            with self.subTest(field=field):
                changed=deepcopy(original);changed[field]=value;path.write_text(json.dumps(changed),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'not_the_same_attempt'):self.existing()
    def test_partial_claim_directory_remains_permanent(self):
        key,_=claims.primary_identity(self.case,self.binding,g.PROTOCOL);(self.root/key).mkdir()
        with self.assertRaisesRegex(ValueError,'already_claimed'):self.claim()
        with self.assertRaisesRegex(ValueError,'registry'):self.existing()
    def test_training_binding_schema_is_not_local_evaluation(self):
        path=self.root/'binding.json';path.write_text(json.dumps({'kind':'axone_main_group_slot_binding'}),encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError,'binding_schema'):g.binding_valid(path,{},None)


if __name__=='__main__':unittest.main()
