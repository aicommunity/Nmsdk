"""Metadata fixtures only; none is a complete P6 matrix or a Native lease."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import distributed_main_completion as c
import robustness_compute_guard as guard
import robustness_native_contract as native
from test_distributed_main_completion import catalog
from test_robustness_distributed_handoff import reference


def fixture(control=c.CTL):
    refs=[dict(path=str(control/name),bytes=123,sha256=str(i+1)*64)for i,name in enumerate(c.AUTHORITY_EVIDENCE)]
    old_record={k:refs[0][k]for k in('bytes','sha256')}
    queue=dict(kind='axone_peer_main_dynamic_queue',queue_source_commit=c.QUEUE_SOURCE,scientific_producer_root=c.SCIENCE_PRODUCER,
        compiled_root_commit=c.MAIN,authority_implementation_commit=c.AUTHORITY_IMPLEMENTATION,observer_recovery_only=True,
        original_failed_authority_preserved=True,predecessor=copy.deepcopy(refs[0]),training_repeated=False,original_g00_repeated=False,
        original_runtime_uncertainty_preserved=True,models_executed_by_authority=False,finished=False,complete=False)
    old={k:queue[k]for k in('kind','queue_source_commit','scientific_producer_root','compiled_root_commit','training_repeated',
        'original_g00_repeated','original_runtime_uncertainty_preserved','models_executed_by_authority')}
    old.update(finished=True,complete=False,last_bin_commit='9b515db21b73d03de3cb59d4ea59e97133222918',failures=[],reader_jobs={},
        error='PermissionError: availability.json',groups=[dict(group_ordinal=i,execution_node=node,
        condition_ids=c.universe()[i*10:(i+1)*10],phase='bootstrap')for i,node in enumerate(('RYZEN7-5825U','MINIPC','AQUA3060'),1)])
    qualification=dict(kind='axone_queue_authority_recovery_source_qualification',finished=True,complete=True,models_executed=False,tests_passed=9,
        actual_Windows_sharing_violation_and_recovery_tested=True,original_three_groups_preserved=True,no_new_dispatch_tickets_or_node_claims=True,
        compiled_source_unchanged=True,producer_source_commit=c.AUTHORITY_IMPLEMENTATION,original_queue_source_commit=c.QUEUE_SOURCE,
        scientific_producer_root=c.SCIENCE_PRODUCER,predecessor_record=old_record,test_owned_job=dict(execution='completed',validity='valid',
        returncode=0,all_processes_closed=True,descendants_terminated=False))
    fence=dict(kind='axone_queue_authority_bootstrap_fence',complete=True,models_executed=False,original_task_not_running=True,
        original_process_absent=True,original_task_result=1,original_task_state=3,predecessor_record=old_record,
        private_bin_commit='9b515db21b73d03de3cb59d4ea59e97133222918')
    return queue,[old,qualification,fence],refs


class AuthorityHandoff(unittest.TestCase):
    def reject(self,change):
        queue,docs,refs=fixture();change(queue,docs,refs)
        with self.assertRaises((ValueError,KeyError)):c.recovery_authority_handoff(queue,docs,refs)
    def test_01_provenance_acceptance_does_not_close_live_queue(self):
        queue,docs,refs=fixture();c.recovery_authority_handoff(queue,docs,refs)
        self.assertIs(queue['complete'],False);self.assertIs(queue['finished'],False)
    def test_02_failed_predecessor_cannot_be_promoted(self):self.reject(lambda q,d,r:d[0].update(complete=True))
    def test_03_predecessor_bytes_are_bound(self):self.reject(lambda q,d,r:q['predecessor'].update(sha256='f'*64))
    def test_04_foreign_implementation_is_rejected(self):self.reject(lambda q,d,r:q.update(authority_implementation_commit='0'*40))
    def test_05_under_enrolled_qualification_is_rejected(self):self.reject(lambda q,d,r:d[1].update(tests_passed=8))
    def test_06_boolean_cannot_be_qualification_count_or_exit_code(self):
        self.reject(lambda q,d,r:d[1].update(tests_passed=True))
        self.reject(lambda q,d,r:d[1]['test_owned_job'].update(returncode=False))
    def test_07_terminated_qualification_is_rejected(self):self.reject(lambda q,d,r:d[1]['test_owned_job'].update(descendants_terminated=True))
    def test_08_original_authority_must_be_closed_at_launch(self):self.reject(lambda q,d,r:d[2].update(original_task_not_running=False))
    def test_09_original_packet_order_is_preserved(self):self.reject(lambda q,d,r:d[0]['groups'][0]['condition_ids'].reverse())
    def test_10_original_execution_node_is_preserved(self):self.reject(lambda q,d,r:d[0]['groups'][0].update(execution_node='AQUA3060'))
    def test_11_reader_derives_actual_file_bytes_instead_of_trusting_references(self):
        with tempfile.TemporaryDirectory()as name:
            control=Path(name);queue,docs,refs=fixture(control)
            for path,doc in zip((control/name for name in c.AUTHORITY_EVIDENCE),docs):
                path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(json.dumps(doc).encode())
            old_record=c.record(control/c.AUTHORITY_EVIDENCE[0]);queue['predecessor']=dict(path=str(control/c.AUTHORITY_EVIDENCE[0]),**old_record)
            for index in(1,2):
                docs[index]['predecessor_record']=old_record;(control/c.AUTHORITY_EVIDENCE[index]).write_bytes(json.dumps(docs[index]).encode())
            actual=c.recovery_authority_evidence(queue,control);self.assertEqual(actual[0],queue['predecessor'])
            path=control/c.AUTHORITY_EVIDENCE[0];path.write_bytes(path.read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'authority_successor_scope'):c.recovery_authority_evidence(queue,control)
    def test_12_fence_cannot_refer_to_different_predecessor(self):self.reject(lambda q,d,r:d[2].update(predecessor_record={}))
    def test_13_only_exact_evidence_paths_are_accepted(self):self.reject(lambda q,d,r:r[1].update(path=str(c.CTL/'foreign/result.json')))
    def test_14_missing_or_boolean_reference_is_rejected(self):
        self.reject(lambda q,d,r:d.pop());self.reject(lambda q,d,r:r[1].update(bytes=True))
    def test_15_changed_proof_stops_future_owned_P7_work(self):
        with tempfile.TemporaryDirectory()as name:
            path=Path(name)/'proof.json';path.write_bytes(b'{}');row=dict(path=str(path),**c.record(path))
            observation=dict(P4_barrier_mode='completed_distributed_main_evaluation_read_back',P4_terminal_readback=dict(
                matrix_pointer=row,control_records=[row],authority_evidence_records=[copy.deepcopy(row)]))
            self.assertIsNone(guard.handoff_changed(observation));observation['P4_terminal_readback']['authority_evidence_records'][0]['sha256']='f'*64
            self.assertEqual(guard.handoff_changed(observation),'completed_P6_or_P4_record_changed')
    def test_16_full310_scope_registers_all_five_actual_control_inputs(self):
        queue,docs,refs=fixture();controls=[c.CTL/c.QUEUE_CONTROL,c.CTL/'qualified-science235-retained-first-owner-01/result.json']
        with patch.object(c,'prerequisites',return_value=(queue,None,controls)),patch.object(c,'authority_evidence',return_value=refs):
            paths=native.completed_main_inputs(native.FULL)
            self.assertEqual(set(paths.values()),set(controls+[Path(r['path'])for r in refs]));self.assertEqual(len(paths),5)
    def test_17_incomplete_gate_precedes_successor_proofs(self):
        queue,docs,refs=fixture()
        with patch.object(c,'read',side_effect=[queue,{}]),patch.object(c,'authority_evidence')as proofs:
            with self.assertRaisesRegex(ValueError,'full_main_queue_not_closed'):c.prerequisites()
            proofs.assert_not_called()
    def test_18_engineering_scope_does_not_claim_main_completion(self):
        with patch.object(c,'prerequisites')as gate:
            self.assertEqual(native.completed_main_inputs(native.ENGINEERING),{});gate.assert_not_called()
    def test_19_full_scope_cannot_skip_unclosed_main_queue(self):
        with patch.object(c,'prerequisites',side_effect=ValueError('unclosed')):
            with self.assertRaisesRegex(ValueError,'unclosed'):native.completed_main_inputs(native.FULL)
    def test_20_catalog_cannot_omit_actual_handoff_proofs(self):
        value=catalog();value['control_records']=[]
        with patch.object(c,'prerequisites',return_value=({},None,[])),patch.object(c,'pointer',return_value=dict(attempt_relative='fixture')),\
            patch.object(c,'member',return_value=Path('fixture')),patch.object(c,'read',return_value=value),patch.object(c,'authority_evidence',return_value=fixture()[2]):
            with self.assertRaisesRegex(ValueError,'exact_authority_handoff_evidence'):c.handoff(Path('unused'),reference(),None,None)


if __name__=='__main__':unittest.main()
