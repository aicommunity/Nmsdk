"""Server-only matrix metadata and mutation guards; fixtures admit no Native."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_completed as c
from Scripts.StructTrain.AxoneTimeLearner import robustness_compute_guard as guard


class CompletedEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper() != 'AQUA3060': raise RuntimeError('server15_only')

    def setUp(self):
        self.root = 'a'*40
        self.state = dict(kind='axone_main_evaluation_matrix_controller',schema_version=1,root_commit=self.root,
            finished=True,complete=True,full_matrix_complete=True,last_group_requested=25,training_repeated=False,
            native_retries_allowed=False,claims_released=False,native_finished=list(range(26)),readers_finished=list(range(26)),
            current_native=None,current_readers=None)
        self.queue = dict(kind='axone_p4_last_four_queue',schema_version=1,producer_root=c.QUEUE_PRODUCER,
            finished=True,complete=True,h13_native_repeated=False,h13_reader_refusal_promoted=False,claims_released=False,
            native_finished=[16,17,18,19],readers_finished=[16,17,18,19],current_native=None,current_readers=None)
        self.matrix = dict(kind=c.KIND,schema_version=1,root_commit=self.root,analysis_complete=True,
            evaluation_matrix_complete=True,models_executed_by_reader=False,training_repeated=False,classification_success_required=False,
            cases=[dict(case_id=name,classifier_accepted_before_test=False,diagnostic_evaluation=True,
                        source_training_complete=False,source_training_native_execution_verified=True)
                   for name in sorted(c.matrix.matrix.all_ids())],
            native_groups=[dict(root_commit=self.root,group_pointer={'path':str(i)},native_cases=10,all_owned_jobs_closed=True)for i in range(26)])

    def test_full_controller_metadata_is_only_a_component(self):
        self.assertIsNone(c.terminal(self.state,self.root))

    def test_partial_slice_cannot_be_a_full_matrix(self):
        for edit in ({'last_group_requested':0},{'full_matrix_complete':False},{'finished':False},{'complete':False}):
            with self.assertRaises(RuntimeError): c.terminal(dict(self.state,**edit),self.root)

    def test_native_and_readers_both_require_all_26_groups(self):
        for field in ('native_finished','readers_finished'):
            value=deepcopy(self.state);value[field].pop()
            with self.assertRaisesRegex(RuntimeError,'all_groups_closed'): c.terminal(value,self.root)

    def test_boolean_group_ordinals_and_active_child_are_refused(self):
        for edit in ({'native_finished':[False,*range(1,26)]},{'current_readers':{'pid':1}}):
            with self.assertRaises(RuntimeError): c.terminal(dict(self.state,**edit),self.root)

    def test_repeated_training_and_released_claims_are_refused(self):
        for field in ('training_repeated','native_retries_allowed','claims_released'):
            with self.assertRaises(RuntimeError): c.terminal(dict(self.state,**{field:True}),self.root)

    def test_actual_closed_p4_native_controller_is_not_p6(self):
        path=Path(r'C:\Projects\nmsdk-axone-control\p4-last-four-195-h16-native-01\controller\result.json')
        actual=c.h.read(path);self.assertTrue(actual['finished']);self.assertTrue(actual['complete'])
        with self.assertRaisesRegex(RuntimeError,'full_26_group_controller'): c.terminal(actual,self.root)

    def test_completed_p4_queue_does_not_imply_completed_p6(self):
        self.assertIsNone(c.queue_terminal(self.queue))
        with self.assertRaises(RuntimeError): c.terminal(self.queue,self.root)

    def test_p4_queue_requires_both_finished_phases(self):
        for field in ('native_finished','readers_finished'):
            value=deepcopy(self.queue);value[field].pop()
            with self.assertRaises(RuntimeError): c.queue_terminal(value)

    def test_other_p4_producer_or_promotion_is_refused(self):
        for edit in ({'producer_root':'f'*40},{'h13_reader_refusal_promoted':True},{'finished':False}):
            with self.assertRaises(RuntimeError): c.queue_terminal(dict(self.queue,**edit))

    def test_all_260_negative_outcomes_remain_in_inventory(self):
        self.assertIsNone(c.inventory(self.matrix,self.root))

    def test_missing_duplicate_or_reordered_outcome_is_refused(self):
        for change in (lambda x:x['cases'].pop(),lambda x:x['cases'].__setitem__(1,x['cases'][0]),lambda x:x['cases'].reverse()):
            value=deepcopy(self.matrix);change(value)
            with self.assertRaisesRegex(RuntimeError,'all_260'): c.inventory(value,self.root)

    def test_reused_or_unclosed_native_group_is_refused(self):
        for field,value in [('group_pointer',{'path':'0'}),('all_owned_jobs_closed',False),('native_cases',9)]:
            original=deepcopy(self.matrix);original['native_groups'][-1][field]=value
            with self.assertRaisesRegex(RuntimeError,'26_closed_native'): c.inventory(original,self.root)

    def test_two_unknown_train_captures_remain_diagnostic(self):
        for row in self.matrix['cases']:
            if row['case_id'] in c.CASES:
                row.update(source_training_complete=True,source_training_native_execution_verified=False)
        self.assertIsNone(c.inventory(self.matrix,self.root))
        row=next(row for row in self.matrix['cases']if row['case_id'] in c.CASES)
        row.update(classifier_accepted_before_test=True,diagnostic_evaluation=False)
        with self.assertRaisesRegex(RuntimeError,'outcome_or_capture'): c.inventory(self.matrix,self.root)

    def test_other_unknown_capture_cannot_be_silently_admitted(self):
        self.matrix['cases'][0]['source_training_native_execution_verified']=False
        with self.assertRaisesRegex(RuntimeError,'outcome_or_capture'): c.inventory(self.matrix,self.root)

    def test_boolean_outcomes_and_training_gate_are_preserved(self):
        for edit in ({'diagnostic_evaluation':1},{'classifier_accepted_before_test':True,'diagnostic_evaluation':False}):
            value=deepcopy(self.matrix);value['cases'][0].update(edit)
            with self.assertRaises(RuntimeError): c.inventory(value,self.root)

    def test_new_handoff_schema_requires_exact_completed_pointer(self):
        source=Path(__file__).resolve().parents[3]
        old=c.h.read(source/c.h.BASE/'P7/engineering-pipeline-source-v1/compute-predecessor.json')
        bound=dict(old,schema_version=3,completed_main_evaluation=dict(root_commit=self.root,producer_root='b'*40,
             pointer_relative='Seals/main-completed/pointer.archive.json',pointer_record={'bytes':123,'sha256':'c'*64}))
        self.assertIsNone(guard.contract(bound))
        for key,value in [('root_commit','bad'),('pointer_relative','Seals/../escape/pointer.archive.json'),('pointer_record',{'bytes':True,'sha256':'c'*64})]:
            changed=deepcopy(bound);changed['completed_main_evaluation'][key]=value
            with self.assertRaises(ValueError): guard.contract(changed)

    def test_missing_real_completed_archive_is_not_synthesized(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(FileNotFoundError):
                c.handoff(Path(temporary),{'pointer_relative':'Seals/absent/pointer.archive.json'},None)

    def test_completed_boundary_mutation_stops_only_our_p7_work(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'actual.json';path.write_text('{}')
            row=dict(path=str(path),**c.record(path))
            observation=dict(P4_barrier_mode='completed_main_evaluation_read_back',P4_terminal_readback=dict(matrix_pointer=row,control_records=[row]))
            self.assertIsNone(guard.handoff_changed(observation))
            path.write_text('{"changed":true}')
            self.assertEqual(guard.handoff_changed(observation),'completed_P6_or_P4_record_changed')

    def owner(self):
        name='Local\\AxoneWorker-00000000-0000-0000-0000-000000000001'
        job=dict(kind='axone_windows_owned_worker_result',schema_version=1,ownership_scope='bound_windows_worker_job',
            execution='completed',validity='valid',returncode=0,all_processes_closed=True,child_resumed=True,
            descendants_terminated=False,job_name=name,process_times={'creation_filetime':'10','exit_filetime':'20'})
        owned=dict(pid=123,suspended_until_limits_applied=True,job_name=name,creation_filetime='10',executable='python.exe')
        args=[]
        for key in ('source-root','data-root','runtime','cache','output','plan','plan-bin-commit'):
            args+=['--'+key,'metadata-fixture']
        args+=['--root-commit',self.root,'--producer-root','b'*40]
        request=dict(job_name=name,python={'path':'python.exe'},arguments=args)
        return job,owned,request

    def test_owner_requires_natural_exact_job_instance(self):
        job,owned,request=self.owner()
        self.assertEqual(c.closed_owner(job,owned,request,self.root,'b'*40)['--root-commit'],self.root)
        for edit in ({'descendants_terminated':True},{'returncode':1},{'all_processes_closed':False}):
            with self.assertRaises(RuntimeError): c.closed_owner(dict(job,**edit),owned,request,self.root,'b'*40)
        owned['creation_filetime']='11'
        with self.assertRaisesRegex(RuntimeError,'exact_owner'): c.closed_owner(job,owned,request,self.root,'b'*40)

    def test_owner_partial_or_duplicate_arguments_cannot_admit_full_matrix(self):
        for extra in (['--last-group','0'],['--root-commit',self.root],['--unregistered','x']):
            job,owned,request=self.owner();request['arguments']+=extra
            with self.assertRaisesRegex(RuntimeError,'owner_full_matrix_arguments'):
                c.closed_owner(job,owned,request,self.root,'b'*40)


if __name__ == '__main__': unittest.main()
