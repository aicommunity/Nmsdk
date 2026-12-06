"""Pure policy fixtures are never Native or numeric-reading evidence."""
import copy,json,os,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
import peer_main_pipeline_queue as q
import peer_main_queue as old
SOURCE=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
PLAN=q.declaration(json.loads((SOURCE/(q.p.BASE+'P6/main-matrix-26x10-v1/plan.json')).read_bytes()))
def reference():return dict(path=r'C:\metadata-fixture-not-evidence.json',bytes=100,sha256='a'*64)
def release(group=1,node='RYZEN7-5825U'):
    value=dict(kind='axone_peer_main_native_transport_release',schema_version=1,complete=True,models_executed=False,
        compiled_root_commit=q.p.ROOT,scientific_producer_root=q.SCIENCE_PRODUCER,group_ordinal=group,execution_node=node,
        all_owned_native_jobs_closed=True,full_numeric_reading_attested=False,classification_attested=False,training_repeated=False,original_g00_repeated=False,
        closed_group_record=reference(),published_index_record=reference(),cases=[])
    for name in PLAN['groups'][group-1]['condition_ids']:value['cases'].append(dict(case_id=name,native_checks_passed=True,transport_audit_complete=True,
        transport_audit=reference(),native_pointer=dict(archive_relative='Seals/fixture-not-evidence/pointer.archive.json',bytes=100,sha256='b'*64),native_manifest_sha256='c'*64))
    return value
def rows():return [dict(group_ordinal=i,execution_node=node,condition_ids=copy.deepcopy(PLAN['groups'][i-1]['condition_ids']),phase='bootstrap')for i,node in q.INITIAL.items()]
def released_rows():
    values=rows();values[0].update(phase='reading',native_transport_release=reference(),native_transport_release_evidence=release());return values
def job():return dict(execution='completed',validity='valid',returncode=0,all_processes_closed=True,descendants_terminated=False)
def numeric():return dict(kind='axone_peer_main_group_finalizer',finished=True,complete=True,all_owned_native_jobs_closed=True,
    models_executed=False,training_repeated=False,original_g00_repeated=False,group_ordinal=1,execution_node='RYZEN7-5825U',
    cases=[dict(case_id=name,native_accounted=True,transport_audit_complete=True,reader_complete=True,native_checks_passed=True,reader_owned_job=job())for name in PLAN['groups'][0]['condition_ids']])
class Pipeline(unittest.TestCase):
    def test_01_original_frozen_declaration_is_unchanged(self):self.assertEqual(PLAN,old.declaration(json.loads((SOURCE/(q.p.BASE+'P6/main-matrix-26x10-v1/plan.json')).read_bytes())))
    def test_02_exact250_and_no_original_g00(self):
        ids=[name for group in PLAN['groups']for name in group['condition_ids']];self.assertEqual(len(set(ids)),250);self.assertFalse(set(ids)&set(PLAN['original_first_group_excluded']))
    def test_03_closed_transport_is_required_before_reusing_executor(self):self.assertIsNone(q.next_assignment(PLAN,rows(),'RYZEN7-5825U',True))
    def test_04_release_does_not_change_reading_into_complete(self):
        values=released_rows();self.assertEqual(q.next_assignment(PLAN,values,'RYZEN7-5825U',True)['group_ordinal'],4);self.assertEqual(values[0]['phase'],'reading')
    def test_05_archived_native_is_not_a_complete_matrix(self):self.assertFalse(q.finished(PLAN,released_rows()))
    def test_06_release_cannot_claim_full_numeric_attestation(self):
        for key in('full_numeric_reading_attested','classification_attested'):
            value=release();value[key]=True
            with self.assertRaises(ValueError):q.transport_released(PLAN,1,'RYZEN7-5825U',value)
    def test_07_every_original_case_is_required(self):
        value=release();value['cases'].pop()
        with self.assertRaises(ValueError):q.transport_released(PLAN,1,'RYZEN7-5825U',value)
    def test_08_wrong_node_cannot_release_another_executor(self):
        with self.assertRaises(ValueError):q.transport_released(PLAN,1,'MINIPC',release())
    def test_09_failed_native_or_transport_is_never_released(self):
        for key in('native_checks_passed','transport_audit_complete'):
            value=release();value['cases'][0][key]=False
            with self.assertRaises(ValueError):q.transport_released(PLAN,1,'RYZEN7-5825U',value)
    def test_10_boolean_reference_or_schema_is_not_an_integer(self):
        value=release();value['closed_group_record']['bytes']=True
        with self.assertRaises(ValueError):q.transport_released(PLAN,1,'RYZEN7-5825U',value)
        value=release();value['schema_version']=True
        with self.assertRaises(ValueError):q.transport_released(PLAN,1,'RYZEN7-5825U',value)
    def test_11_duplicate_group_is_rejected(self):
        values=rows();values.append(copy.deepcopy(values[0]))
        with self.assertRaises(ValueError):q.validate_rows(PLAN,values)
    def test_12_two_computing_groups_on_one_node_are_rejected(self):
        values=rows();values.append(dict(group_ordinal=4,execution_node='RYZEN7-5825U',condition_ids=PLAN['groups'][3]['condition_ids'],phase='published'))
        with self.assertRaises(ValueError):q.validate_rows(PLAN,values)
    def test_13_closed_native_reading_and_one_new_compute_group_are_distinct(self):
        values=released_rows();values.append(q.next_assignment(PLAN,values,'RYZEN7-5825U',True));values[-1]['phase']='published';q.validate_rows(PLAN,values)
        self.assertIsNone(q.next_assignment(PLAN,values,'RYZEN7-5825U',True))
    def test_14_numeric_review_blocks_further_assignments(self):
        values=released_rows();values[0]['phase']='review';self.assertIsNone(q.next_assignment(PLAN,values,'RYZEN7-5825U',True))
    def test_15_lowest_missing_group_keeps_exact_conditions(self):
        values=released_rows();next_row=q.next_assignment(PLAN,values,'RYZEN7-5825U',True)
        self.assertEqual(next_row['condition_ids'],PLAN['groups'][3]['condition_ids']);self.assertEqual(next_row['phase'],'prepared')
    def test_16_calibration_and_classifier_outcomes_are_not_scheduling_predicates(self):
        values=released_rows();values[0].update(classifier_accepted=False,calibration_confirmed=False,TP=0,FN=1)
        self.assertEqual(q.next_assignment(PLAN,values,'RYZEN7-5825U',True)['group_ordinal'],4)
    def test_17_full_reader_still_requires_all_ten_closed_readers(self):self.assertTrue(q.reader_closed(PLAN,1,'RYZEN7-5825U',numeric(),job()))
    def test_18_incomplete_numeric_reading_is_not_complete(self):
        value=numeric();value['cases'][0]['reader_complete']=False
        with self.assertRaises(ValueError):q.reader_closed(PLAN,1,'RYZEN7-5825U',value,job())
    def test_19_terminated_numeric_owner_is_not_complete(self):
        value=job();value['descendants_terminated']=True
        with self.assertRaises(ValueError):q.reader_closed(PLAN,1,'RYZEN7-5825U',numeric(),value)
    def test_20_a_shape_reference_without_release_evidence_is_rejected(self):
        values=rows();values[0]['native_transport_release']=reference()
        with self.assertRaises((ValueError,KeyError)):q.validate_rows(PLAN,values)
if __name__=='__main__':unittest.main()
