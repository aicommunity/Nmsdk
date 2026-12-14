"""Faults in lifecycle evidence; these fixtures never execute or represent neurons."""
import copy
import json
import unittest
import first_reference_lifecycle as p


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.job=dict(kind='axone_windows_owned_worker_result',validity='valid',all_processes_closed=True,
            descendants_terminated=False,child_resumed=True,execution='completed',returncode=0)
        self.terminal=dict(kind='axone_server15_native_gate',complete=True,source_commit='a'*40,expected_cases=7,
            partition='all',selected_test_id=None,native_checks_passed=True)
        self.ticket=dict(kind='axone_main_disk_reservation',purpose='native',token='test-token',attempt_id='test-seven',
            case_id='test_full',root_commit='a'*40,storage_id='archive',volume_serial='volume',reserved_bytes=1024)
        self.pointer=dict(kind='axone_server15_archive_pointer',attempt_relative='NativeChecks/test-seven',
            archive_id='archive',volume_serial='volume',total_bytes=512,
            status=dict(role='native',process_closure='bound_windows_job_closed'))
        self.record=dict(bytes=10,sha256='b'*64)
        self.row=dict(state='committed',attempt_id='test-seven',case_id='test_full',root_commit='a'*40,token='test-token',
            requested=1024,actual=512,ticket_record=json.dumps(self.record),closure_record=json.dumps(self.pointer))
    def execution(self):return p.closed_execution(self.job,self.terminal,'a'*40,7)
    def quantity(self):return p.committed_allocation(self.row,self.ticket,self.pointer,
        expected_attempt='test-seven',expected_case='test_full',expected_root='a'*40,ticket_record=self.record)
    def test_closed_positive_harness_does_not_attest_science(self):
        self.assertFalse(self.execution()['scientific_success_attested'])
    def test_closed_negative_harness_is_retained(self):
        self.job.update(execution='process_error',returncode=1);self.terminal['native_checks_passed']=False
        self.assertFalse(self.execution()['native_harness_passed'])
    def test_live_execution_is_rejected(self):
        self.job['all_processes_closed']=False
        with self.assertRaisesRegex(ValueError,'outer_job_not_closed'):self.execution()
    def test_force_closed_execution_is_rejected(self):
        self.job['descendants_terminated']=True
        with self.assertRaisesRegex(ValueError,'outer_job_not_closed'):self.execution()
    def test_metadata_failure_is_not_a_valid_negative_wave(self):
        self.terminal['complete']=False
        with self.assertRaisesRegex(ValueError,'native_terminal_scope'):self.execution()
    def test_partial_seven_is_rejected(self):
        self.terminal['expected_cases']=6
        with self.assertRaisesRegex(ValueError,'native_terminal_scope'):self.execution()
    def test_harness_exit_mismatch_is_rejected(self):
        self.terminal['native_checks_passed']=False
        with self.assertRaisesRegex(ValueError,'outer_harness_status'):self.execution()
    def test_committed_actual_pointer_is_accepted(self):
        self.assertEqual(self.quantity()['actual_primary_bytes'],512)
    def test_reservation_is_not_settlement(self):
        self.row['state']='reserved'
        with self.assertRaisesRegex(ValueError,'quantity_row_not_committed'):self.quantity()
    def test_another_attempt_cannot_settle_this_native(self):
        self.row['attempt_id']='other'
        with self.assertRaisesRegex(ValueError,'quantity_row_not_committed'):self.quantity()
    def test_analysis_ticket_cannot_replace_native(self):
        self.ticket['purpose']='analysis'
        with self.assertRaisesRegex(ValueError,'quantity_ticket_binding'):self.quantity()
    def test_a_different_closed_pointer_is_rejected(self):
        self.row['closure_record']='{}'
        with self.assertRaisesRegex(ValueError,'quantity_closure_binding'):self.quantity()
    def test_actual_size_is_bound_to_the_pointer(self):
        self.row['actual']=513
        with self.assertRaisesRegex(ValueError,'quantity_closure_binding'):self.quantity()
    def test_unstarted_pointer_cannot_attest_execution(self):
        self.pointer['status']['process_closure']='not_started'
        with self.assertRaisesRegex(ValueError,'quantity_closure_binding'):self.quantity()
    def test_only_whole_archive_and_quantity_can_promote_a_pure_reader(self):
        parsed=dict(primary_evidence_consistent=True,conditions=7,samples_read=4207,execution_attested=False,
            full_seal_verified=False,quantity_settlement_verified=False,training_attested=False,full_P8_accepted=False,
            classification_evaluated=False,profile_selected_automatically=False,potential_units='arbitrary_model_units')
        seal=dict(full_archive_verified=True,pointer='actual-digest')
        value=p.attest_reading(parsed,seal,copy.deepcopy(seal),self.quantity())
        self.assertTrue(value['execution_attested']);self.assertFalse(value['training_attested'])
        changed=dict(seal,pointer='changed')
        with self.assertRaisesRegex(ValueError,'whole_archive_changed'):p.attest_reading(parsed,seal,changed,self.quantity())


if __name__=='__main__':unittest.main()
