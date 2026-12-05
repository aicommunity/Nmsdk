"""Scientific-negative outcomes schedule normally; technical uncertainty never does."""
import copy,json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path[:0]=[str(Path(__file__).resolve().parent),r'C:\Projects\nmsdk-axone-control\qualified-science234-source-01']
import peer_main_queue as q
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
class Scheduling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=q.declaration(json.loads((BASE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-matrix-26x10-v1/plan.json').read_bytes()))
    def rows(self,phase='complete'):
        return [dict(group_ordinal=i,execution_node=node,condition_ids=copy.deepcopy(self.plan['groups'][i-1]['condition_ids']),phase=phase)for i,node in q.INITIAL.items()]
    def test_exact250_original_conditions_with_first_ten_excluded(self):
        ids=[x for g in self.plan['groups']for x in g['condition_ids']];self.assertEqual(len(ids),250);self.assertEqual(len(set(ids)),250)
        self.assertFalse(set(ids)&set(self.plan['original_first_group_excluded']))
    def test_bootstrap_or_reading_cannot_issue_another_group(self):
        for phase in ('bootstrap','reading','prepared','published'):
            self.assertIsNone(q.next_assignment(self.plan,self.rows(phase),'MINIPC',True))
    def test_ready_node_gets_lowest_unassigned_group_only_once(self):
        rows=self.rows();first=q.next_assignment(self.plan,rows,'MINIPC',True);self.assertEqual(first['group_ordinal'],4);rows.append(first)
        self.assertIsNone(q.next_assignment(self.plan,rows,'MINIPC',True));second=q.next_assignment(self.plan,rows,'RYZEN7-5825U',True);self.assertEqual(second['group_ordinal'],5)
    def test_no_assignment_without_actual_resource_availability(self):self.assertIsNone(q.next_assignment(self.plan,self.rows(),'MINIPC',False))
    def test_technical_review_blocks_only_its_node(self):
        rows=self.rows();rows[1]['phase']='review';self.assertIsNone(q.next_assignment(self.plan,rows,'MINIPC',True))
        self.assertEqual(q.next_assignment(self.plan,rows,'RYZEN7-5825U',True)['group_ordinal'],4)
    def test_g00_duplicates_or_changed_condition_membership_are_rejected(self):
        for variant in ('zero','duplicate','changed'):
            rows=self.rows()
            if variant=='zero':rows[0]['group_ordinal']=0
            elif variant=='duplicate':rows.append(copy.deepcopy(rows[0]))
            else:rows[0]['condition_ids'][0]='other_condition'
            with self.assertRaises(ValueError):q.validate_rows(self.plan,rows)
    def fixture(self):
        job=dict(execution='completed',validity='valid',returncode=0,all_processes_closed=True,descendants_terminated=False)
        value=dict(kind='axone_peer_main_group_finalizer',finished=True,complete=True,all_owned_native_jobs_closed=True,group_ordinal=1,
            execution_node='RYZEN7-5825U',models_executed=False,training_repeated=False,original_g00_repeated=False,
            cases=[dict(case_id=case,native_accounted=True,transport_audit_complete=True,reader_complete=True,native_checks_passed=True,
                classifier_accepted_before_test=False,diagnostic_evaluation=True,reader_owned_job=copy.deepcopy(job))for case in self.plan['groups'][0]['condition_ids']])
        return value,job
    def test_diagnostic_no_gap_and_scientific_negatives_are_not_technical_failures(self):
        value,job=self.fixture();self.assertTrue(q.reader_closed(self.plan,1,'RYZEN7-5825U',value,job))
    def test_reader_must_close_both_native_and_every_auxiliary_job(self):
        for kind in ('native','reader','owner','transport','boolean_exit'):
            value,job=self.fixture()
            if kind=='native':value['all_owned_native_jobs_closed']=False
            elif kind=='reader':value['cases'][0]['reader_owned_job']['all_processes_closed']=False
            elif kind=='owner':job['descendants_terminated']=True
            elif kind=='transport':value['cases'][0]['transport_audit_complete']=False
            else:job['returncode']=False
            with self.assertRaises(ValueError):q.reader_closed(self.plan,1,'RYZEN7-5825U',value,job)
    def test_all25_complete_groups_are_required(self):
        rows=self.rows();self.assertFalse(q.finished(self.plan,rows))
        while (row:=q.next_assignment(self.plan,rows,'MINIPC',True))is not None:row['phase']='complete';rows.append(row)
        self.assertTrue(q.finished(self.plan,rows));rows[-1]['phase']='reading';self.assertFalse(q.finished(self.plan,rows))

if __name__=='__main__':unittest.main()
