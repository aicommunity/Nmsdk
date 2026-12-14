"""Metadata boundary tests; fixtures never close the real scientific matrix."""
import copy,unittest
from pathlib import Path
from unittest.mock import patch
import distributed_main_completion as c
import robustness_native_contract as native
from test_queue_authority_handoff import fixture as legacy

def fixture():
    old,docs,refs=legacy()
    refs += [dict(path=str(c.CTL/name),bytes=123,sha256=f'{i+4:064x}')for i,name in enumerate(c.PIPELINE_EVIDENCE[3:])]
    short=lambda i:{k:refs[i][k]for k in('bytes','sha256')}
    old.update(failures=[dict(group=1,error='ValueError: peer_main_evaluation_queue_reader_owner_not_closed')],reader_jobs={},groups=copy.deepcopy(docs[0]['groups']))
    old['groups'][0]['phase']='review'
    observer=dict(kind='axone_first_scientific_groups_independent_reading',finished=False,complete=False,models_executed=False,
        readings=[],pending=[dict(group=2,node='n08'),dict(group=3,node='n15')],failures=[dict(group_ordinal=1,owned_job=dict(all_processes_closed=True))])
    job=dict(execution='completed',validity='valid',returncode=0,all_processes_closed=True,descendants_terminated=False)
    qualification=dict(kind='axone_peer_main_pipeline_queue_source_qualification',finished=True,complete=True,models_executed=False,
        producer_source_commit=c.PIPELINE_IMPLEMENTATION,source_tests_passed=32,actual_ten_Native_archive_and_transport_release_verified=True,
        g01_transport_release_record=short(7),compiled_source_unchanged=True,original_sources_unchanged=True,source_projection_unchanged=True,
        no_new_dispatch_tickets_or_node_claims=True,stages=[dict(stage=s,owned_job=copy.deepcopy(job))for s in('source_tests','actual_ten_saved_archives_and_transport')])
    fence=dict(kind='axone_queue_pipeline_exact_observer_fence',finished=True,complete=True,models_stopped=False,Native_restarted=False,
        old_original_results_modified=False,producer_source_commit=c.PIPELINE_IMPLEMENTATION,no_new_execution_tickets=True,
        separate_g01_reader_not_touched=True,old_files_retained_with_original_finished_false=True,queue246_record=short(3),first235_record=short(4),
        targets=[dict(role=role,pid=pid,identity=dict(creation_filetime=created),suspended=True,terminated=True,no_worker_children_verified=True,
            controlled_exit_code=9001,console_closed_naturally=True)for role,pid,created in
            [('queue246',14896,'134409946345126803'),('first235',5264,'134409772357409098')]])
    release=dict(kind='axone_peer_main_native_transport_release',schema_version=1,complete=True,models_executed=False,compiled_root_commit=c.MAIN,
        scientific_producer_root=c.SCIENCE_PRODUCER,metadata_producer_root=c.PIPELINE_IMPLEMENTATION,group_ordinal=1,execution_node='RYZEN7-5825U',
        all_owned_native_jobs_closed=True,full_numeric_reading_attested=False,classification_attested=False,training_repeated=False,original_g00_repeated=False,
        cases=[dict(case_id=name,native_checks_passed=True,transport_audit_complete=True)for name in c.universe()[10:20]])
    queue=dict(kind=old['kind'],queue_source_commit=c.QUEUE_SOURCE,scientific_producer_root=c.SCIENCE_PRODUCER,compiled_root_commit=c.MAIN,
        authority_implementation_commit=c.PIPELINE_IMPLEMENTATION,metadata_pipeline_recovery_only=True,original_failed_authorities_preserved=True,
        predecessor=copy.deepcopy(refs[3]),observer_fence=copy.deepcopy(refs[6]),full_numeric_reading_still_required_for_every_group=True,
        training_repeated=False,original_g00_repeated=False,original_runtime_uncertainty_preserved=True,models_executed_by_authority=False,
        finished=False,complete=False)
    return queue,docs+[old,observer,qualification,fence,release],refs

class PipelineAuthorityHandoff(unittest.TestCase):
    def reject(self,change):
        q,d,r=fixture();change(q,d,r)
        with self.assertRaises((ValueError,KeyError)):c.authority_handoff(q,d,r)
    def test_01_live_provenance_never_completes_P6(self):
        q,d,r=fixture();c.authority_handoff(q,d,r);self.assertIs(q['complete'],False)
    def test_02_requires_eight_actual_records(self):self.reject(lambda q,d,r:d.pop())
    def test_03_246_must_keep_finished_false(self):self.reject(lambda q,d,r:d[3].update(finished=True))
    def test_04_235_must_keep_finished_false(self):self.reject(lambda q,d,r:d[4].update(finished=True))
    def test_05_original_failure_cannot_disappear(self):self.reject(lambda q,d,r:d[4].update(failures=[]))
    def test_06_original236_still_cannot_be_promoted(self):self.reject(lambda q,d,r:d[0].update(complete=True))
    def test_07_exact246_predecessor_bytes(self):self.reject(lambda q,d,r:q['predecessor'].update(sha256='f'*64))
    def test_08_exact_fence_bytes(self):self.reject(lambda q,d,r:q['observer_fence'].update(bytes=1))
    def test_09_full_numeric_barrier_required(self):self.reject(lambda q,d,r:q.update(full_numeric_reading_still_required_for_every_group=False))
    def test_10_source_count_is_integer_32(self):
        self.reject(lambda q,d,r:d[5].update(source_tests_passed=31));self.reject(lambda q,d,r:d[5].update(source_tests_passed=True))
    def test_11_both_source_jobs_must_close_naturally(self):self.reject(lambda q,d,r:d[5]['stages'][1]['owned_job'].update(descendants_terminated=True))
    def test_12_source_release_bytes_are_bound(self):self.reject(lambda q,d,r:d[5]['g01_transport_release_record'].update(bytes=1))
    def test_13_fence_does_not_allow_model_stops(self):self.reject(lambda q,d,r:d[6].update(models_stopped=True))
    def test_14_only_exact_observers(self):self.reject(lambda q,d,r:d[6]['targets'][1].update(pid=5270))
    def test_15_pid_reuse_is_rejected(self):self.reject(lambda q,d,r:d[6]['targets'][0]['identity'].update(creation_filetime='0'))
    def test_16_active_worker_child_is_rejected(self):self.reject(lambda q,d,r:d[6]['targets'][0].update(no_worker_children_verified=False))
    def test_17_reader249_was_not_touched(self):self.reject(lambda q,d,r:d[6].update(separate_g01_reader_not_touched=False))
    def test_18_fence_pins_both_original_documents(self):self.reject(lambda q,d,r:d[6]['first235_record'].update(sha256='f'*64))
    def test_19_transport_is_never_numeric_attestation(self):self.reject(lambda q,d,r:d[7].update(full_numeric_reading_attested=True))
    def test_20_transport_is_never_classifier_attestation(self):self.reject(lambda q,d,r:d[7].update(classification_attested=True))
    def test_21_exact_ten_original_conditions_required(self):self.reject(lambda q,d,r:d[7]['cases'].reverse())
    def test_22_all310_parents_register_ten_control_inputs(self):
        q,d,r=fixture();controls=[c.CTL/c.QUEUE_CONTROL,c.CTL/'qualified-science235-retained-first-owner-01/result.json']
        with patch.object(c,'prerequisites',return_value=(q,None,controls)),patch.object(c,'authority_evidence',return_value=r):
            self.assertEqual(set(native.completed_main_inputs(native.FULL).values()),set(controls+[Path(ref['path'])for ref in r]))
            self.assertEqual(len(native.completed_main_inputs(native.FULL)),10)
    def test_23_original246_failure_cannot_disappear(self):self.reject(lambda q,d,r:d[3].update(failures=[]))
    def test_24_different246_failure_is_rejected(self):self.reject(lambda q,d,r:d[3]['failures'][0].update(error='different failure'))

if __name__=='__main__':unittest.main()
