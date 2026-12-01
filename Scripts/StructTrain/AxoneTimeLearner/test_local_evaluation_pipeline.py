"""P6 metadata guards and one actual auxiliary reader job; no neural models."""
from copy import deepcopy
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_all_span_local_evaluation_pipeline as p
from windows_owned_worker import OwnedWorker


class LocalEvaluationPipeline(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        base=Path(os.environ['AXONE_LOCAL_PIPELINE_TEST_ROOT']).resolve(strict=True)
        self.temp=tempfile.TemporaryDirectory(prefix='p6-pipeline-unit-',dir=base);self.root=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def row(self):
        return {'training_complete':False,'calibration':{'confirmed':True},'classifier_accepted_before_test':False,
            'diagnostic_evaluation':True,'actual_evaluation_windows':317,'actual_samples':317*30001}
    def test_primary_analysis_is_number_one(self):
        p.analysis_number(False,1)
        with self.assertRaises(RuntimeError):p.analysis_number(False,2)
    def test_analysis_only_starts_with_a_fresh_number_two(self):
        p.analysis_number(True,2);p.analysis_number(True,99)
        for value in (0,1,100):
            with self.subTest(value=value),self.assertRaises(RuntimeError):p.analysis_number(True,value)
    def test_bool_is_not_an_analysis_number(self):
        with self.assertRaises(RuntimeError):p.analysis_number(False,True)
    def test_non_integer_is_not_an_analysis_number(self):
        with self.assertRaises(RuntimeError):p.analysis_number(False,1.)
    def test_metadata_threshold_keeps_shutdown_margin(self):
        self.assertEqual(p.guard_reason(p.META-p.MARGIN,10**12,64),'metadata_stop_threshold')
    def test_minimum_free_space_is_checked(self):
        self.assertEqual(p.guard_reason(0,63,64),'minimum_free_disk_bytes')
    def test_headroom_is_accepted(self):
        self.assertIsNone(p.guard_reason(p.META-p.MARGIN-1,64,64))
    def test_failed_training_remains_a_diagnostic_outcome(self):p.outcome_scope(self.row())
    def test_unconfirmed_calibration_remains_diagnostic(self):
        row=self.row();row['training_complete']=True;row['calibration']['confirmed']=False;p.outcome_scope(row)
    def test_failed_training_cannot_be_promoted(self):
        row=self.row();row.update(classifier_accepted_before_test=True,diagnostic_evaluation=False)
        with self.assertRaisesRegex(RuntimeError,'diagnostic_classification'):p.outcome_scope(row)
    def test_partial_window_inventory_is_rejected(self):
        row=self.row();row['actual_evaluation_windows']=316
        with self.assertRaisesRegex(RuntimeError,'sample_inventory'):p.outcome_scope(row)
    def test_missing_sample_is_rejected(self):
        row=self.row();row['actual_samples']-=1
        with self.assertRaisesRegex(RuntimeError,'sample_inventory'):p.outcome_scope(row)
    def test_overlapping_metadata_paths_are_counted_once(self):
        folder=self.root/'records';folder.mkdir();path=folder/'a';path.write_bytes(b'12345')
        self.assertEqual(p.tree_bytes([folder,path,folder]),5)
    def test_unresolved_previous_reader_prevents_reanalysis(self):
        job=self.root/'Experiments/pipeline-unit/reader-job';job.mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeError,'unresolved_prior_reader'):p.require_closed_readers(self.root,'unit')
    def test_actual_closed_auxiliary_reader_allows_reanalysis(self):
        data=Path(os.environ['AXONE_LOCAL_PIPELINE_TEST_ROOT']).resolve(strict=True)/'actual-closed-aux-reader'
        job=data/'Experiments/pipeline-unit/reader-job';job.parent.mkdir(parents=True)
        with OwnedWorker(python=sys.executable,entry=Path(__file__).with_name('windows_worker_probe.py'),arguments=['positive'],
            output=job,memory_bytes=256*1024**2,maximum_processes=8,maximum_wall_seconds=10) as worker:
            result=worker.wait()
        self.assertIs(result['all_processes_closed'],True);self.assertEqual(result['returncode'],0)
        p.require_closed_readers(data,'unit')
    def test_complete_source_inventory_contains_all_five_spans(self):
        source=Path(os.environ['AXONE_LOCAL_PIPELINE_SOURCE_ROOT']).resolve(strict=True);values=p.ids(source)
        self.assertEqual(len(values),50)
        self.assertEqual({int(value.split('_')[0][4:]) for value in values},{25,50,100,200,480})


if __name__=='__main__':unittest.main(verbosity=2)
