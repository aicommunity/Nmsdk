"""Server-only checks of main P6 group boundaries; no model is executed."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_group_admission as a
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_group_state as state
from Scripts.StructTrain.AxoneTimeLearner import run_main_evaluation_native_group as group
from Scripts.StructTrain.AxoneTimeLearner import run_main_evaluation_pipeline as pipeline


def pair():
    selected=sorted(group.matrix.all_ids())[0]
    config=dict(kind='axone_main_evaluation_configuration',runtime_execution_allowed=True,id=selected,
        execution_limits=dict(maximum_wall_seconds=1800,maximum_memory_bytes=4*a.GIB,
            maximum_primary_bytes=2*a.GIB,maximum_log_bytes=64*1024**2,minimum_free_bytes=64*a.GIB,
            guard_poll_seconds=1.,resource_rule='unit_resource_rule'),
        source_isi_s=[.01,.02,.03,.04],source_input_fingerprint_sha256='1'*64,
        training_binding=dict(case_id=selected),test_used_for_selection=False)
    recipe=dict(kind='axone_main_evaluation_contract',protocol_id=a.PROTOCOL,runtime_execution_allowed=True,
        group_execution_allowed=True,maximum_native_workers=10,group_resource_profile=a.PROFILE,
        expected_test_ids=[a.PREFIX+selected],bound_condition_ids=[selected])
    return recipe,config


class MainEvaluationGroups(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def test_exact_main_evaluation_recipe(self):
        recipe,config=pair();a.recipe_valid(recipe,a.PREFIX+config['id'])

    def test_legacy_or_disabled_recipe_cannot_authorize_group(self):
        for field,value in [('group_execution_allowed',False),('maximum_native_workers',1),
            ('maximum_native_workers',True),('group_resource_profile','local-evaluation-ten-native-1GiB-v1'),
            ('kind','axone_main_training_contract'),('protocol_id','P4-main-axone-training-v3')]:
            recipe,config=pair();recipe[field]=value
            with self.assertRaisesRegex(RuntimeError,'main_eval_group_recipe'):a.recipe_valid(recipe,a.PREFIX+config['id'])

    def test_unknown_selected_case_is_rejected(self):
        recipe,_=pair()
        with self.assertRaisesRegex(RuntimeError,'main_eval_group_recipe'):a.recipe_valid(recipe,a.PREFIX+'unknown')

    def test_resource_profile_changes_only_execution_metadata(self):
        _,config=pair();original=deepcopy(config);proof=dict(scope='unit_metadata_only_not_execution_admission')
        profiled=a.apply_resource_profile(config,proof)
        self.assertEqual(config,original)
        self.assertEqual(profiled['execution_limits']['maximum_memory_bytes'],a.GIB)
        restored=deepcopy(profiled)
        for field in ('binding_version','group_resource_profile','group_control_admission'):restored.pop(field)
        restored['execution_limits']=original['execution_limits']
        self.assertEqual(restored,original)
        profiled['group_control_admission']['extra']=True;self.assertNotIn('extra',proof)

    def test_resource_profile_cannot_be_applied_twice(self):
        _,config=pair();profiled=a.apply_resource_profile(config,{})
        with self.assertRaisesRegex(RuntimeError,'already_applied'):a.apply_resource_profile(profiled,{})

    def test_profile_requires_explicit_one_gib_and_version_four(self):
        recipe,config=pair();profiled=a.apply_resource_profile(config,{})
        a.condition_valid(recipe,profiled,a.PREFIX+config['id'],a.GIB,1800)
        for field,value in [('binding_version',3),('binding_version',True),('group_resource_profile','other')]:
            bad=deepcopy(profiled);bad[field]=value
            with self.assertRaisesRegex(RuntimeError,'explicit_resource'):a.condition_valid(recipe,bad,a.PREFIX+config['id'],a.GIB,1800)

    def test_native_limits_must_equal_the_condition(self):
        recipe,config=pair();profiled=a.apply_resource_profile(config,{})
        for memory,wall in [(4*a.GIB,1800),(a.GIB,1801)]:
            with self.assertRaisesRegex(RuntimeError,'explicit_resource'):a.condition_valid(recipe,profiled,a.PREFIX+config['id'],memory,wall)

    def test_group_identity_binds_order_and_exact_source(self):
        ids=sorted(group.matrix.all_ids())[:10]
        first=group.group_identity('a'*40,ids)
        self.assertNotEqual(first,group.group_identity('b'*40,ids))
        self.assertNotEqual(first,group.group_identity('a'*40,list(reversed(ids))))

    def test_group_identity_rejects_missing_duplicate_or_unknown_cases(self):
        ids=sorted(group.matrix.all_ids())[:10]
        for values in [ids[:9],ids+[ids[0]],ids[:9]+[ids[0]],ids[:9]+['unknown']]:
            with self.assertRaisesRegex(RuntimeError,'ten_unique_known'):group.group_identity('a'*40,values)
        with self.assertRaisesRegex(RuntimeError,'ten_unique_known'):group.group_identity('unit',ids)

    def test_memory_admission_requires_two_consecutive_adequate_samples(self):
        readings=iter([0,group.REQUIRED_AVAILABLE_MEMORY,0,group.REQUIRED_AVAILABLE_MEMORY,group.REQUIRED_AVAILABLE_MEMORY])
        clock=[0.];observed=[]
        def sleep(seconds):clock[0]+=seconds
        accepted=group.wait_for_group_memory(lambda:next(readings),observed.append,clock=lambda:clock[0],sleep=sleep)
        self.assertEqual(accepted['observations'],5);self.assertEqual(accepted['consecutive_adequate_observations'],2)
        self.assertFalse(any(r['memory_admitted'] for r in observed[:-1]))

    def test_memory_wait_has_a_finite_pre_worker_failure(self):
        clock=[0.]
        def sleep(seconds):clock[0]+=seconds
        with self.assertRaisesRegex(RuntimeError,'expired_before_workers'):
            group.wait_for_group_memory(lambda:0,lambda value:None,clock=lambda:clock[0],sleep=sleep,timeout=2.)

    def test_first_group_reader_does_not_authorize_another_native(self):
        args=SimpleNamespace(analysis_only=False,analysis_number=1,native_preexecuted=True,native_group_pointer=Path('unit'))
        self.assertTrue(pipeline.reader_mode(args))
        args.native_group_pointer=None
        with self.assertRaisesRegex(RuntimeError,'first_group_reader_mode'):pipeline.reader_mode(args)

    def test_reader_retry_and_first_group_reader_are_distinct(self):
        args=SimpleNamespace(analysis_only=True,analysis_number=2,native_preexecuted=True,native_group_pointer=Path('unit'))
        with self.assertRaisesRegex(RuntimeError,'first_group_reader_mode'):pipeline.reader_mode(args)
        args.native_preexecuted=False
        with self.assertRaisesRegex(RuntimeError,'unused_group_pointer'):pipeline.reader_mode(args)
        args.native_group_pointer=None;self.assertFalse(pipeline.reader_mode(args))

    def test_closed_group_metadata_does_not_attest_classification(self):
        ids=sorted(group.matrix.all_ids())[:10]
        value=dict(kind=state.KIND,schema_version=1,analysis_complete=True,native_group_complete=True,
            all_owned_worker_jobs_closed=True,independent_evaluation_audit_complete=False,
            classification_attested=False,new_training=False,
            cases={key:dict(native_pointer=dict(path='unit-'+str(i)))for i,key in enumerate(ids)})
        state.checked_inventory(value)
        for field in ('classification_attested','new_training','independent_evaluation_audit_complete'):
            bad=deepcopy(value);bad[field]=True
            with self.assertRaisesRegex(RuntimeError,'complete_inventory'):state.checked_inventory(bad)
        bad=deepcopy(value);bad['cases'][ids[1]]['native_pointer']['path']=bad['cases'][ids[0]]['native_pointer']['path']
        with self.assertRaisesRegex(RuntimeError,'reused_native_pointer'):state.checked_inventory(bad)

    def test_actual_closed_p4_group_is_not_a_p6_group(self):
        path=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Experiments\main-native-11b4de07-h00-01\result.json')
        actual=json.loads(path.read_bytes())
        self.assertTrue(actual['native_group_complete']);self.assertEqual(len(actual['cases']),10)
        with self.assertRaisesRegex(RuntimeError,'complete_inventory'):state.checked_inventory(actual)


if __name__=='__main__':unittest.main()
