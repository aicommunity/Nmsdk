"""Server-only accounting/lineage fixtures; no model is executed by these tests."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import conduction_matrix as m


class ConductionMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.root=Path(os.environ['AXONE_CONDUCTION_SOURCE_ROOT'])
        cls.cases=m.x.r.e.cases(cls.root)

    def rows(self):
        return [{**{k:c[k] for k in m.FIELDS},'capture_valid':True,'association':{'complete_one_to_one':True},
            'csv_sha256':'a'*64} for c in self.cases]

    def test_partition_covers_468_once_in_47_groups(self):
        groups=m.partitions(c['id'] for c in self.cases)
        self.assertEqual(list(map(len,groups)),[10]*46+[8]);self.assertEqual(sum(groups,[]),sorted(c['id'] for c in self.cases))
    def test_partition_is_order_independent(self):
        ids=[c['id'] for c in self.cases];self.assertEqual(m.partitions(ids),m.partitions(reversed(ids)))
    def test_duplicate_primary_members_are_refused(self):
        ids=[c['id'] for c in self.cases];ids[-1]=ids[0]
        with self.assertRaisesRegex(RuntimeError,'exact_inventory'):m.partitions(ids)
    def test_incomplete_primary_inventory_is_refused(self):
        with self.assertRaisesRegex(RuntimeError,'exact_inventory'):m.partitions(c['id'] for c in self.cases[:-1])
    def test_all_valid_captures_complete_the_matrix(self):
        v=m.summarize(self.cases,self.rows());self.assertTrue(v['conduction_matrix_complete']);self.assertEqual(v['valid_captures'],468)
        self.assertFalse(v['full_P1_accepted']);self.assertFalse(v['inferential_pooling_performed'])
    def test_conduction_loss_is_a_valid_completed_measurement(self):
        rows=self.rows();rows[0]['association']['complete_one_to_one']=False
        v=m.summarize(self.cases,rows);self.assertTrue(v['conduction_matrix_complete']);self.assertEqual(v['complete_conduction_conditions'],467)
        self.assertEqual(sum(f['valid_conduction_losses'] for f in v['families']),1)
    def test_native_failure_is_not_counted_as_conduction_loss(self):
        rows=self.rows();rows[0]=m.failed_row(self.cases[0],'native','fixture capture error')
        v=m.summarize(self.cases,rows);self.assertFalse(v['conduction_matrix_complete']);self.assertEqual(v['valid_captures'],467)
        self.assertEqual(v['invalid_capture_stages'],{'native':1});self.assertTrue(v['all_declared_conditions_accounted'])
    def test_reader_failure_retains_the_condition(self):
        rows=self.rows();rows[0]=m.failed_row(self.cases[0],'reader','fixture reader error')
        v=m.summarize(self.cases,rows);self.assertEqual(v['condition_count'],468);self.assertEqual(v['invalid_capture_stages'],{'reader':1})
    def test_all_invalid_captures_do_not_complete_the_science_matrix(self):
        v=m.summarize(self.cases,[m.failed_row(c,'native','fixture failure') for c in self.cases])
        self.assertEqual(v['valid_captures'],0);self.assertEqual(v['cold_repeat_groups'],156);self.assertFalse(v['conduction_matrix_complete'])
    def test_missing_outcome_cannot_be_imputed(self):
        with self.assertRaisesRegex(RuntimeError,'missing_or_duplicate'):m.summarize(self.cases,self.rows()[:-1])
    def test_duplicate_outcome_is_refused(self):
        rows=self.rows();rows[-1]=deepcopy(rows[0])
        with self.assertRaisesRegex(RuntimeError,'missing_or_duplicate'):m.summarize(self.cases,rows)
    def test_changed_clock_is_refused(self):
        rows=self.rows();rows[0]['frequency_hz']*=10
        with self.assertRaisesRegex(RuntimeError,'condition_changed'):m.summarize(self.cases,rows)
    def test_changed_repeat_identity_is_refused(self):
        rows=self.rows();rows[0]['cold_repeat_index']=2
        with self.assertRaisesRegex(RuntimeError,'condition_changed'):m.summarize(self.cases,rows)
    def test_numeric_capture_flag_is_refused(self):
        rows=self.rows();rows[0]['capture_valid']=1
        with self.assertRaisesRegex(RuntimeError,'condition_changed'):m.summarize(self.cases,rows)
    def test_invalid_capture_cannot_supply_a_negative_association(self):
        rows=self.rows();rows[0]=m.failed_row(self.cases[0],'native','fixture');rows[0]['association']={'complete_one_to_one':False}
        with self.assertRaisesRegex(RuntimeError,'invalid_capture_not_conduction_loss'):m.summarize(self.cases,rows)
    def test_cold_repeats_keep_distinct_csv_hashes(self):
        rows=self.rows();rows[0]['csv_sha256']='b'*64
        v=m.summarize(self.cases,rows);self.assertEqual(v['deterministic_repeat_groups_equal'],155)
    def test_declared_reader_resource_limits(self):
        v=m.configuration(self.root);self.assertEqual(v['reader_memory_bytes'],2*m.x.GIB)
        self.assertEqual(v['reader_parallelism'],1);self.assertEqual(v['reader_wall_seconds'],1800);self.assertFalse(v['runtime_execution_allowed'])
    def result(self):
        case=self.cases[0]
        return dict(kind='axone_conduction_operating_envelope_analysis',analysis_complete=True,source_commit='a'*40,
            condition_id=case['id'],native_manifest_sha256='b'*64,producer_sha256='c'*64,row=self.rows()[0])
    def test_reader_result_bound_to_source_native_and_condition(self):
        self.assertTrue(m.checked_row(self.result(),self.cases[0],'a'*40,'b'*64,'c'*64)['capture_valid'])
    def test_foreign_reader_result_is_refused(self):
        for field in ('source_commit','condition_id','native_manifest_sha256','producer_sha256'):
            v=self.result();v[field]='foreign'
            with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,'result_binding'):
                m.checked_row(v,self.cases[0],'a'*40,'b'*64,'c'*64)
    def test_first_and_explicit_later_reader_modes(self):
        m.reader_number(False,1);m.reader_number(True,2);m.reader_number(True,99)
        for only,number in ((False,2),(True,1),(True,100),(False,True)):
            with self.subTest(only=only,number=number),self.assertRaisesRegex(RuntimeError,'explicit_analysis_retry'):m.reader_number(only,number)
    def test_unknown_prior_job_closure_prevents_another_reader(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);folder=root/'Experiments/pipeline-case-reader-01';folder.mkdir(parents=True)
            (folder/'result.json').write_text(json.dumps(dict(reader_started=True,finished=True)))
            with self.assertRaisesRegex(RuntimeError,'prior_closure_unknown'):m.require_closed_readers(root,'case')
    def test_closed_prior_reader_allows_an_explicit_new_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);folder=root/'Experiments/pipeline-case-reader-01';(folder/'reader-job').mkdir(parents=True)
            (folder/'result.json').write_text(json.dumps(dict(reader_started=True,finished=True)))
            (folder/'reader-job/result.json').write_text(json.dumps(dict(all_processes_closed=True)))
            m.require_closed_readers(root,'case')
    def pipeline(self):
        return dict(kind=m.PIPELINE,root_commit='a'*40,condition_id='one',producer_sha256='b'*64,finished=True,
            analysis_complete=True,reader_started=True,all_owned_reader_processes_closed=True,model_executed=False)
    def test_unclosed_pipeline_cannot_be_accepted(self):
        v=self.pipeline();v['all_owned_reader_processes_closed']=False
        with self.assertRaisesRegex(RuntimeError,'unresolved_reader'):m.checked_pipeline(v,'one','a'*40,'b'*64)
    def test_pipeline_cannot_claim_independence_after_model_execution(self):
        v=self.pipeline();v['model_executed']=True
        with self.assertRaisesRegex(RuntimeError,'not_independent_or_closed'):m.checked_pipeline(v,'one','a'*40,'b'*64)
    def test_new_completed_analysis_kinds_are_supported_by_the_real_archive_adapter(self):
        seal=m.x.h.load('conduction_matrix_test_seal',self.root/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            for kind in (m.PIPELINE,m.BATCH,'axone_conduction_matrix_source_preparation'):
                (path/'result.json').write_text(json.dumps(dict(kind=kind,analysis_complete=True)))
                self.assertTrue(seal.terminal(path,'analysis')['analysis_complete'])
    def test_negative_analysis_kind_remains_negative_in_the_archive(self):
        seal=m.x.h.load('conduction_matrix_negative_seal',self.root/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);(path/'result.json').write_text(json.dumps(dict(kind=m.BATCH,analysis_complete=False)))
            self.assertFalse(seal.terminal(path,'analysis')['analysis_complete'])
    def test_unknown_analysis_kind_is_not_admitted(self):
        seal=m.x.h.load('conduction_matrix_unknown_seal',self.root/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);(path/'result.json').write_text(json.dumps(dict(kind='unknown',analysis_complete=True)))
            with self.assertRaisesRegex(RuntimeError,'analysis_not_terminal'):seal.terminal(path,'analysis')


if __name__=='__main__':unittest.main(verbosity=2)
