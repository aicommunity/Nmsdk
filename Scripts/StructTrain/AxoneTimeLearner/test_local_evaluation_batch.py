"""Value-level P6 matrix checks; no Native archive or execution attestation is made."""
from copy import deepcopy
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_all_span_local_evaluation_batch as b


class LocalEvaluationBatch(unittest.TestCase):
    def setUp(self):
        self.source=Path(os.environ['AXONE_LOCAL_PIPELINE_SOURCE_ROOT']).resolve(strict=True)
        self.temp=tempfile.TemporaryDirectory(prefix='p6-batch-unit-',dir=Path(os.environ['AXONE_LOCAL_PIPELINE_TEST_ROOT']).resolve(strict=True))
        self.root=Path(self.temp.name);self.c=SimpleNamespace(source=self.source,data=self.root)
        self.ids=b.ordered(b.p.ids(self.source))
    def tearDown(self):self.temp.cleanup()
    def fixture(self):
        cases=[];parents=[]
        for i,key in enumerate(self.ids):
            ap=self.root/'Seals'/('unit-analysis-'+str(i))/'pointer.archive.json'
            np=self.root/'Seals'/('unit-native-'+str(i))/'pointer.archive.json'
            item={'case_id':key,'native_pointer':{'path':str(np)},'analysis_pointer':{'path':str(ap),'sha256':'metadata-sha-'+str(i)},
                'native_manifest_sha256':'metadata-manifest-'+str(i),'training_complete':False,
                'classifier_accepted_before_test':False,'diagnostic_evaluation':True,'actual_evaluation_windows':317,'actual_samples':317*30001}
            cases.append(item);parents.append({'case_id':key,'analysis_pointer':ap.relative_to(self.root).as_posix(),
                'analysis_pointer_sha256':item['analysis_pointer']['sha256'],'native_pointer':np.relative_to(self.root).as_posix(),
                'native_manifest_sha256':item['native_manifest_sha256']})
        row={'kind':'axone_all_spans_local_m4_evaluation_summary','analysis_complete':True,'model_executed':False,
            'condition_count':50,'verified_native_cases':50,'windows_source_root':str(self.source),
            'producer_sha256':b.record(self.source/(b.h.SCRIPTS+'Analyze-Server15AllSpanLocalEvaluationSummary.py'))['sha256'],
            'parents':parents,'actual_windows':50*317,'actual_samples':50*317*30001,'classifiers_accepted':0,'diagnostic_outcomes':50,
            'conditions':[{k:item[k] for k in ('case_id','training_complete','classifier_accepted_before_test','diagnostic_evaluation',
                'actual_evaluation_windows','actual_samples')} for item in cases]}
        return row,cases
    def test_numeric_span_order(self):
        self.assertEqual(self.ids[0],'span25_uniform_managed');self.assertEqual(self.ids[-1],'span480_hetero_activity_frozen')
        self.assertEqual(b.ordered(reversed(self.ids)),self.ids)
    def test_ten_outcomes_for_every_duration(self):
        self.assertEqual(len(self.ids),50)
        for span in (25,50,100,200,480):self.assertEqual(sum(v.startswith(f'span{span}_') for v in self.ids),10)
    def test_duplicate_condition_is_rejected(self):
        with self.assertRaises(RuntimeError):b.ordered([self.ids[0]]*2)
    def test_foreign_condition_is_rejected(self):
        with self.assertRaises(RuntimeError):b.ordered(['classic_span25'])
    def test_subset_preserves_declared_order(self):
        self.assertEqual(b.ordered([self.ids[-1],self.ids[0]]),[self.ids[0],self.ids[-1]])
    def test_attempt_number_matches_native_delegate(self):
        index={'configurations':{key:{} for key in reversed(self.ids)}}
        for key in self.ids:self.assertEqual(b.attempt(index,'a'*40,key),f'alme-aaaaaaaa-{sorted(self.ids).index(key):03d}-01')
    def test_unknown_attempt_is_rejected(self):
        with self.assertRaises(RuntimeError):b.attempt({'configurations':{}},'a'*40,'unknown')
    def test_complete_metadata_preserves_all_diagnostic_outcomes(self):
        row,cases=self.fixture();b.check_summary(row,self.c,cases)
    def test_missing_summary_parent_is_rejected(self):
        row,cases=self.fixture();row['parents'].pop()
        with self.assertRaisesRegex(RuntimeError,'fifty_parents'):b.check_summary(row,self.c,cases)
    def test_analysis_pointer_hash_cannot_be_substituted(self):
        row,cases=self.fixture();row['parents'][0]['analysis_pointer_sha256']='other'
        with self.assertRaisesRegex(RuntimeError,'pointer_binding'):b.check_summary(row,self.c,cases)
    def test_summary_source_cannot_be_substituted(self):
        row,cases=self.fixture();row['windows_source_root']=str(self.root)
        with self.assertRaisesRegex(RuntimeError,'summary_scope'):b.check_summary(row,self.c,cases)
    def test_wrong_window_total_is_rejected(self):
        row,cases=self.fixture();row['actual_windows']-=1
        with self.assertRaisesRegex(RuntimeError,'sample_inventory'):b.check_summary(row,self.c,cases)
    def test_missing_sample_is_rejected(self):
        row,cases=self.fixture();row['actual_samples']-=1
        with self.assertRaisesRegex(RuntimeError,'sample_inventory'):b.check_summary(row,self.c,cases)
    def test_new_training_flag_is_not_a_read_only_summary(self):
        row,cases=self.fixture();row['model_executed']=True
        with self.assertRaisesRegex(RuntimeError,'summary_scope'):b.check_summary(row,self.c,cases)
    def test_unresolved_previous_summary_job_prevents_reanalysis(self):
        (self.root/'summary-job-01').mkdir()
        with self.assertRaisesRegex(RuntimeError,'unresolved_summary_job'):b.require_closed_summaries(self.root)
    def test_diagnostic_outcome_cannot_be_promoted_in_total(self):
        row,cases=self.fixture();row['classifiers_accepted']=1;row['diagnostic_outcomes']=49
        with self.assertRaisesRegex(RuntimeError,'acceptance_counts'):b.check_summary(row,self.c,cases)


if __name__=='__main__':unittest.main(verbosity=2)
