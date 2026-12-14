"""Policy fault fixtures; these are not Native results or archive attestations."""
import copy,unittest
import peer_main_pipeline_queue as q
import peer_main_technical_closure as t
import test_peer_main_pipeline_queue as base
PLAN=base.PLAN

def job(success=False):
    return dict(execution='completed'if success else'process_error',validity='valid',returncode=0 if success else 1,
        all_processes_closed=True,descendants_terminated=False,
        process_times=dict(creation_filetime='10',exit_filetime='20'))

def closure(group=1,node='RYZEN7-5825U'):
    value=dict(kind=t.KIND,schema_version=1,finished=True,complete=True,execution_accounted=True,
        group_ordinal=group,execution_node=node,compiled_root_commit=q.p.ROOT,scientific_producer_root=q.SCIENCE_PRODUCER,
        metadata_producer_root='a'*40,all_owned_native_jobs_closed=True,all_finalizer_reader_jobs_closed=True,
        models_executed=False,training_repeated=False,native_retried=False,original_g00_repeated=False,
        native_checks_attested=False,full_numeric_reading_attested=False,classification_attested=False,
        scientific_matrix_complete=False,failed_finalizer_owned_job=job(),
        evidence={name:base.reference()for name in ('closed_group','failed_finalizer','failed_finalizer_job',
            'published_index','publication','source_qualification','protocol','source_manifest','frozen_plan')},cases=[])
    for name in PLAN['groups'][group-1]['condition_ids']:
        value['cases'].append(dict(case_id=name,native_checks_passed=False,native_accounted=True,
            transport_audit_complete=False,reader_complete=False,reader_state='not_started',inner_job=job(),outer_job=job(),
            native_pointer=base.reference(),native_result=base.reference(),inner_job_record=base.reference(),
            outer_job_record=base.reference(),capacity_ticket=base.reference(),native_manifest_sha256='b'*64,
            capacity_settlement=dict(state='committed',actual_bytes=10,requested_bytes=100),
            retained_data_completeness='not_attested_by_this_receipt',loaded_native_files_capture='present_in_original_process_result'))
    return value

def rows():
    values=base.rows();values[0].update(phase='technical_closed',technical_closure_reference=base.reference(),
        technical_closure_evidence=closure(),technical_closure_owned_job=base.job());return values

class Technical(unittest.TestCase):
    def test_01_closed_failure_releases_only_executor(self):
        values=rows();self.assertEqual(q.next_assignment(PLAN,values,'RYZEN7-5825U',True)['group_ordinal'],4)
        self.assertEqual(values[0]['phase'],'technical_closed');self.assertFalse(q.finished(PLAN,values))
    def test_02_review_without_applied_admission_still_blocks(self):
        values=rows();values[0]['phase']='review';self.assertIsNone(q.next_assignment(PLAN,values,'RYZEN7-5825U',True))
    def test_03_phase_without_validated_evidence_is_rejected(self):
        for field in ('technical_closure_reference','technical_closure_evidence','technical_closure_owned_job'):
            value=rows();del value[0][field]
            with self.subTest(field=field),self.assertRaises((ValueError,KeyError)):q.validate_rows(PLAN,value)
    def test_04_incomplete_new_admission_job_cannot_release(self):
        value=rows();value[0]['technical_closure_owned_job']['all_processes_closed']=False
        with self.assertRaises(ValueError):q.validate_rows(PLAN,value)
    def test_05_all_exact_original_conditions_are_required(self):
        for change in ('missing','duplicate','order'):
            value=closure()
            if change=='missing':value['cases'].pop()
            elif change=='duplicate':value['cases'][-1]=copy.deepcopy(value['cases'][0])
            else:value['cases'].reverse()
            with self.subTest(change=change),self.assertRaises(ValueError):t.validate(value,PLAN,1,'RYZEN7-5825U')
    def test_06_open_or_unidentified_process_is_not_closed(self):
        for field,changed in (('all_processes_closed',False),('returncode',None),('execution','running'),
                              ('execution','invented'),('validity','incomplete'),('process_times',{})):
            value=closure();value['cases'][0]['inner_job'][field]=changed
            with self.subTest(field=field,changed=changed),self.assertRaises(ValueError):t.validate(value,PLAN,1,'RYZEN7-5825U')
    def test_07_missing_runtime_capture_remains_unknown_but_closed(self):
        for validity in ('provenance_missing','invalid_or_incomplete'):
            value=closure();row=value['cases'][-1];row['inner_job']['validity']=validity
            row['loaded_native_files_capture']='absent_in_original_process_result'
            with self.subTest(validity=validity):
                self.assertTrue(t.validate(value,PLAN,1,'RYZEN7-5825U'));self.assertFalse(t.natural(row['inner_job']))
    def test_08_unknown_capture_cannot_attest_positive_native(self):
        value=closure();row=value['cases'][0];row.update(native_checks_passed=True,inner_job=job(True),outer_job=job(True))
        row['inner_job']['validity']='provenance_missing'
        with self.assertRaises(ValueError):t.validate(value,PLAN,1,'RYZEN7-5825U')
    def test_09_metadata_cannot_promote_scientific_success(self):
        for field in ('models_executed','training_repeated','native_retried','original_g00_repeated','native_checks_attested',
                      'full_numeric_reading_attested','classification_attested','scientific_matrix_complete'):
            value=closure();value[field]=True
            with self.subTest(field=field),self.assertRaises(ValueError):t.validate(value,PLAN,1,'RYZEN7-5825U')
    def test_10_execution_and_scientific_completion_remain_distinct(self):
        values=rows()
        for row in values[1:]:row['phase']='complete'
        for ordinal in range(4,26):values.append(dict(group_ordinal=ordinal,execution_node='AQUA3060',phase='complete',condition_ids=PLAN['groups'][ordinal-1]['condition_ids']))
        self.assertTrue(q.execution_finished(PLAN,values));self.assertFalse(q.finished(PLAN,values))
    def test_11_unsettled_or_exceeded_reservation_is_rejected(self):
        for field,changed in (('state','reserved'),('actual_bytes',101),('actual_bytes',True),('requested_bytes',0)):
            value=closure();value['cases'][0]['capacity_settlement'][field]=changed
            with self.subTest(field=field,changed=changed),self.assertRaises(ValueError):t.validate(value,PLAN,1,'RYZEN7-5825U')
    def test_12_started_reader_must_actually_be_closed(self):
        value=closure();row=value['cases'][0];row.update(reader_state='closed_failed',reader_owned_job=job())
        self.assertTrue(t.validate(value,PLAN,1,'RYZEN7-5825U'))
        row['reader_owned_job']['all_processes_closed']=False
        with self.assertRaises(ValueError):t.validate(value,PLAN,1,'RYZEN7-5825U')
    def test_13_retained_prefix_is_never_complete_test(self):
        value=closure();value['cases'][0]['retained_data_completeness']='complete'
        with self.assertRaises(ValueError):t.validate(value,PLAN,1,'RYZEN7-5825U')
    def test_14_old_positive_path_does_not_use_technical_admission(self):
        self.assertTrue(q.reader_closed(PLAN,1,'RYZEN7-5825U',base.numeric(),base.job()))
        self.assertTrue(q.transport_released(PLAN,1,'RYZEN7-5825U',base.release()))

if __name__=='__main__':unittest.main()
