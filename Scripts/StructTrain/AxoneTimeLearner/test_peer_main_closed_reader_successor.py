"""Metadata-only faults for the g10 reader recovery; no neural fixtures."""
import copy
import unittest
import peer_main_closed_reader_successor as s
import peer_main_pipeline_queue as q
import test_peer_main_pipeline_queue as base
import test_peer_main_technical_closure as technical
import test_peer_main_queue_successor as earlier


def fixture():
    original=earlier.fixture();plan=original['plan'];prior=original['prior'];prior['authority_implementation_commit']=s.PREVIOUS
    prior.update(reader_jobs={},native_retries_allowed=False,scientific_matrix_complete=False)
    completed=original['completed']
    for group in (7,8):
        row=next(row for row in prior['groups'] if row['group_ordinal']==group)
        final=copy.deepcopy(base.numeric());final.update(group_ordinal=group,execution_node=row['execution_node'])
        for case,name in zip(final['cases'],row['condition_ids']):case['case_id']=name
        completed[group]=final;row.update(phase='complete',finalizer=earlier.reference('C:/fixture-only/g'+str(group)+'/result.json'),finalizer_owned_job=base.job())
    row=next(row for row in prior['groups'] if row['group_ordinal']==6)
    row.update(phase='technical_closed',technical_closure_reference=base.reference(),
        technical_closure_evidence=technical.closure(6,'AQUA3060'),technical_closure_owned_job=base.job())
    for group,node,phase in ((9,'RYZEN7-5825U','published'),(10,'MINIPC','review'),(11,'MINIPC','published')):
        row=dict(group_ordinal=group,execution_node=node,condition_ids=copy.deepcopy(plan['groups'][group-1]['condition_ids']),phase=phase)
        if group==10:row.update(error='retained original reader closure failure',finalizer_owned_job=dict(base.job(),returncode=1,execution='process_error'))
        prior['groups'].append(row)
    recovered=copy.deepcopy(base.numeric());recovered.update(group_ordinal=10,execution_node='MINIPC')
    for case,name in zip(recovered['cases'],plan['groups'][9]['condition_ids']):case['case_id']=name
    prior_ref=earlier.reference('C:/fixture-only/queue299.json')
    fence=dict(kind=s.KIND,finished=True,complete=True,predecessor=prior_ref,models_stopped=False,native_repeated=False,
        old_result_modified=False,dispatch_tickets_modified=False,claims_modified=False,same_process_handle_used=True,
        no_worker_children_verified=True,console_closed_naturally=True,original_files_preserved=True,last_bin_ref_preserved=True,
        tickets_inventory=base.reference(),claims_inventory=base.reference(),process_image=base.reference(),
        retained_process_proof=dict(pid=s.PID,identity=dict(creation_filetime=s.CREATION),
            same_handle_exit_times=dict(creation_filetime=s.CREATION,exit_filetime=str(int(s.CREATION)+10000000)),
            same_process_handle_used=True,no_worker_children_verified=True,console_closed_naturally=True,controlled_exit_code=9002))
    return dict(plan=plan,prior=prior,completed=completed,recovered=recovered,recovered_job=base.job(),
        producer='e'*40,prior_record=prior_ref,fence=fence,fence_record=base.reference(),recovered_record=base.reference())


class ClosedReader(unittest.TestCase):
    def test_closed_recovery_preserves_all_other_rows_and_failures(self):
        value=fixture();before=copy.deepcopy(value['prior']);state=s.adopt(**value)
        self.assertEqual(value['prior'],before)
        self.assertEqual(state['failures'],before['failures']);self.assertEqual(state['last_bin_commit'],before['last_bin_commit'])
        for old,new in zip(before['groups'],state['groups']):
            if old['group_ordinal']==10:
                self.assertEqual(new['phase'],'complete');self.assertEqual(new['reader_recovery_predecessor_row'],old)
            else:self.assertEqual(old,new)
    def test_native_and_scientific_success_are_not_promoted(self):
        state=s.adopt(**fixture());self.assertFalse(state['complete']);self.assertFalse(state['finished'])
        self.assertFalse(state['native_retries_allowed']);self.assertFalse(state['scientific_matrix_complete'])
    def test_live_reader_blocks_adoption(self):
        for key in ('cache','phase'):
            value=fixture()
            if key=='cache':value['prior']['reader_jobs']={'11':{}}
            else:value['prior']['groups'][-1]['phase']='reading'
            with self.subTest(key=key),self.assertRaises(ValueError):s.adopt(**value)
    def test_different_authority_or_runtime_is_rejected(self):
        for key in ('queue_source_commit','scientific_producer_root','compiled_root_commit','authority_implementation_commit'):
            value=fixture();value['prior'][key]='0'*40
            with self.subTest(key=key),self.assertRaises(ValueError):s.adopt(**value)
    def test_missing_previous_complete_document_is_rejected(self):
        value=fixture();del value['completed'][7]
        with self.assertRaises(ValueError):s.adopt(**value)
    def test_recovered_reader_requires_actual_natural_closure(self):
        for key,setting in (('returncode',1),('all_processes_closed',False),('descendants_terminated',True)):
            value=fixture();value['recovered_job'][key]=setting
            with self.subTest(key=key),self.assertRaises(ValueError):s.adopt(**value)
    def test_every_case_requires_reader_closure(self):
        value=fixture();value['recovered']['cases'][3]['reader_owned_job']['all_processes_closed']=False
        with self.assertRaises(ValueError):s.adopt(**value)
    def test_recovered_case_inventory_must_match_original_ten(self):
        value=fixture();value['recovered']['cases'].reverse()
        with self.assertRaises(ValueError):s.adopt(**value)
    def test_quality_outcomes_are_not_scheduling_predicates(self):
        value=fixture()
        for case in value['recovered']['cases']:case.update(calibration_accepted=False,TP=0,FP=256,FN=1)
        self.assertEqual(s.adopt(**value)['groups'][9]['phase'],'complete')
    def test_no_other_review_can_be_hidden(self):
        value=fixture();value['prior']['groups'][-1]['phase']='review'
        with self.assertRaises(ValueError):s.adopt(**value)
    def test_technical_group6_remains_technical(self):
        value=fixture();value['prior']['groups'][5]['technical_closure_evidence']['classification_attested']=True
        with self.assertRaises(ValueError):s.adopt(**value)
    def test_extra_or_changed_assignments_are_rejected(self):
        for setting in ('extra','condition','node'):
            value=fixture()
            if setting=='extra':value['prior']['groups'].append(copy.deepcopy(value['prior']['groups'][-1]))
            elif setting=='condition':value['prior']['groups'][-1]['condition_ids'][0]='other'
            else:value['prior']['groups'][9]['execution_node']='AQUA3060'
            with self.subTest(setting=setting),self.assertRaises(ValueError):s.adopt(**value)
    def test_fence_is_bound_to_exact_process_and_creation(self):
        for setting in ('pid','creation','exit'):
            value=fixture();proof=value['fence']['retained_process_proof']
            if setting=='pid':proof['pid']+=1
            elif setting=='creation':proof['identity']['creation_filetime']='1'
            else:proof['same_handle_exit_times']['creation_filetime']='1'
            with self.subTest(setting=setting),self.assertRaises(ValueError):s.adopt(**value)
    def test_fence_must_preserve_files_and_exclude_workers(self):
        for key,setting in (('models_stopped',True),('claims_modified',True),('no_worker_children_verified',False),('last_bin_ref_preserved',False)):
            value=fixture();value['fence'][key]=setting
            with self.subTest(key=key),self.assertRaises(ValueError):s.adopt(**value)
    def test_fenced_snapshot_and_actual_recovery_records_are_required(self):
        for setting in ('snapshot','recovery'):
            value=fixture()
            if setting=='snapshot':value['prior_record']=dict(value['prior_record'],sha256='f'*64)
            else:value['recovered_record']={}
            with self.subTest(setting=setting),self.assertRaises(ValueError):s.adopt(**value)
    def test_group11_is_not_replayed_or_discarded(self):
        value=fixture();state=s.adopt(**value)
        self.assertEqual(state['groups'][-1],value['prior']['groups'][-1])
        self.assertIsNone(q.next_assignment(value['plan'],state['groups'],'MINIPC',True))
