"""P4 scope/resource semantics; synthetic reports never attest actual models."""
from copy import deepcopy
from pathlib import Path
import os
import socket
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as g


def metadata_fixture():
    names = ['serial_0', *['parallel_'+str(i) for i in range(10)]]
    return {'kind':'axone_native_group_control_analysis','schema_version':1,'analysis_complete':True,
        'group_execution_accepted_for_m4_control':True,'maximum_verified_workers':10,'actual_native_cases':11,
        'windows':99,'samples_per_window':30001,'source_commit':g.TEN_ROOT,'ten_native_processes_overlapped':True,
        'all_declared_native_processes_overlapped':True,'all_parallel_physical_traces_equal_serial_and_legacy':True,
        'models_executed_by_reader':False,'native_process_intervals_filetime':{
            name:([1,2] if name=='serial_0' else [10+i,100+i]) for i,name in enumerate(names)},
        'trace_rows':[{'case_id':name,'windows':9,'samples_per_window':30001,'native_manifest_sha256':str(i%10)*64,
                       'trace_sha256':['a'*64]*18} for i,name in enumerate(names)]}


class MainGroupAdmission(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.proof=metadata_fixture()
        self.case='axone_span25_c25pf_ns_canonical_b128'
        self.selected='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+self.case
        self.recipe={'kind':'axone_main_training_contract','protocol_id':'P4-main-axone-training-v3',
            'runtime_execution_allowed':True,'expected_test_ids':[self.selected]}
        self.config={'kind':'axone_main_training_configuration','id':self.case,'runtime_execution_allowed':True,
            'binding_version':3,'group_resource_profile':g.PROFILE,'execution_limits':{
                'maximum_memory_bytes':g.GIB,'maximum_wall_seconds':1800,'maximum_primary_bytes':2*g.GIB,
                'maximum_log_bytes':64*1024**2,'minimum_free_bytes':64*g.GIB,'guard_poll_seconds':1.,
                'resource_rule':'fixture-only'},'scientific_fields':{'isi_s':[.000520833,.00416667,.00833333,.0125],
                    'maximum_presentations':128,'seed':None}}

    def condition(self, **kw):
        return g.condition_valid(self.recipe,self.config,kw.get('selected',self.selected),
            kw.get('memory_bytes',g.GIB),kw.get('wall_seconds',1800))

    def test_full_metadata_is_still_not_execution_authority(self):
        value=g.control_summary(self.proof)
        self.assertEqual(value['windows'],99);self.assertFalse(value['execution_authorized'])

    def test_explicit_new_profile_metadata_remains_non_authoritative(self):
        self.proof['source_commit']='a'*40
        value=g.control_summary(self.proof,control_root_commit='a'*40)
        self.assertFalse(value['execution_authorized'])
        with self.assertRaisesRegex(RuntimeError,'full_ten_control'):g.control_summary(self.proof)

    def test_new_profile_requires_full_commit_not_abbreviation(self):
        with self.assertRaisesRegex(RuntimeError,'exact_source_required'):
            g.control_summary(self.proof,control_root_commit='a'*8)

    def test_old_three_worker_result_cannot_admit_ten(self):
        self.proof['maximum_verified_workers']=3
        with self.assertRaisesRegex(RuntimeError,'full_ten_control'):g.control_summary(self.proof)

    def test_ten_claim_without_serial_reference_is_refused(self):
        self.proof['actual_native_cases']=10
        with self.assertRaisesRegex(RuntimeError,'full_ten_control'):g.control_summary(self.proof)

    def test_missing_window_cannot_be_rounded_to_ninety_nine(self):
        self.proof['windows']=98
        with self.assertRaisesRegex(RuntimeError,'full_ten_control'):g.control_summary(self.proof)

    def test_failed_control_cannot_admit_science(self):
        self.proof['analysis_complete']=False
        with self.assertRaisesRegex(RuntimeError,'full_ten_control'):g.control_summary(self.proof)

    def test_wrong_compiled_source_cannot_borrow_control(self):
        self.proof['source_commit']='0'*40
        with self.assertRaisesRegex(RuntimeError,'full_ten_control'):g.control_summary(self.proof)

    def test_boolean_schema_is_rejected(self):
        self.proof['schema_version']=True
        with self.assertRaisesRegex(RuntimeError,'full_ten_control'):g.control_summary(self.proof)

    def test_missing_native_interval_is_rejected(self):
        del self.proof['native_process_intervals_filetime']['parallel_9']
        with self.assertRaisesRegex(RuntimeError,'control_intervals'):g.control_summary(self.proof)

    def test_boolean_kernel_time_is_rejected(self):
        self.proof['native_process_intervals_filetime']['parallel_0'][0]=True
        with self.assertRaisesRegex(RuntimeError,'control_intervals'):g.control_summary(self.proof)

    def test_serial_reference_must_precede_parallel_group(self):
        self.proof['native_process_intervals_filetime']['serial_0']=[1,50]
        with self.assertRaisesRegex(RuntimeError,'control_overlap'):g.control_summary(self.proof)

    def test_pairwise_activity_without_common_ten_way_overlap_is_refused(self):
        self.proof['native_process_intervals_filetime']['parallel_9']=[110,200]
        with self.assertRaisesRegex(RuntimeError,'control_overlap'):g.control_summary(self.proof)

    def test_changed_physical_trace_is_rejected(self):
        self.proof['trace_rows'][9]['trace_sha256'][0]='b'*64
        with self.assertRaisesRegex(RuntimeError,'trace_inventory'):g.control_summary(self.proof)

    def test_missing_feedback_csv_hash_is_rejected(self):
        self.proof['trace_rows'][3]['trace_sha256'].pop()
        with self.assertRaisesRegex(RuntimeError,'trace_inventory'):g.control_summary(self.proof)

    def test_duplicated_case_cannot_fill_eleven_rows(self):
        self.proof['trace_rows'][10]=deepcopy(self.proof['trace_rows'][9])
        with self.assertRaisesRegex(RuntimeError,'trace_inventory'):g.control_summary(self.proof)

    def test_explicit_one_gib_profile_is_checked_without_running_it(self):
        self.assertIsNone(self.condition())

    def test_existing_four_gib_configuration_is_not_silently_overridden(self):
        self.config['execution_limits']['maximum_memory_bytes']=4*g.GIB
        with self.assertRaisesRegex(RuntimeError,'explicit_resource_configuration'):self.condition(memory_bytes=4*g.GIB)

    def test_missing_explicit_profile_is_refused(self):
        del self.config['group_resource_profile']
        with self.assertRaisesRegex(RuntimeError,'explicit_resource_configuration'):self.condition()

    def test_old_binding_version_is_refused(self):
        self.config['binding_version']=2
        with self.assertRaisesRegex(RuntimeError,'explicit_resource_configuration'):self.condition()

    def test_wall_limit_must_match_published_configuration(self):
        with self.assertRaisesRegex(RuntimeError,'explicit_resource_configuration'):self.condition(wall_seconds=1801)

    def test_unbound_runtime_false_configuration_is_refused(self):
        self.config['runtime_execution_allowed']=False
        with self.assertRaises(ValueError):self.condition()

    def test_evaluation_recipe_cannot_enter_training_scope(self):
        self.recipe['kind']='axone_main_evaluation_contract'
        with self.assertRaisesRegex(RuntimeError,'training_recipe'):self.condition()

    def test_another_declared_condition_cannot_replace_the_selected_one(self):
        with self.assertRaisesRegex(RuntimeError,'training_recipe'):self.condition(selected=self.selected+'different')

    def test_resource_profile_changes_no_scientific_field_or_runtime_permission(self):
        old=deepcopy(self.config);old['runtime_execution_allowed']=False
        old['binding_version']=2;old['execution_limits']['maximum_memory_bytes']=4*g.GIB
        value=g.apply_resource_profile(old,{'metadata_fixture_only':True})
        self.assertEqual(old['execution_limits']['maximum_memory_bytes'],4*g.GIB)
        self.assertFalse(value['runtime_execution_allowed'])
        for key in old:
            if key not in ('binding_version','execution_limits','group_resource_profile'):
                self.assertEqual(value[key],old[key])
        for key in old['execution_limits']:
            if key not in ('maximum_memory_bytes','resource_rule'):
                self.assertEqual(value['execution_limits'][key],old['execution_limits'][key])

    def test_real_passed_unrelated_native_gate_cannot_be_ten_control(self):
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        unrelated=data/'Seals/common-conditions-full-89d084b1-01/pointer.archive.json'
        self.assertTrue(unrelated.is_file())
        with self.assertRaisesRegex(RuntimeError,'pinned_control_pointer'):
            g.verify_control(data,Path(os.environ['AXONE_MAIN_PHASE_SOURCE_ROOT']),'0'*40,None,unrelated)


if __name__=='__main__':unittest.main()
