"""Server-only filesystem/control tests. No synthetic data grants Native admission."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_evaluation_claim as claims
import run_main_evaluation_pipeline as p


def result(training=True,confirmed=True,windows=317):
    accepted=training and confirmed
    return dict(source_training_complete=training,calibration=dict(confirmed=confirmed),
        classifier_accepted_before_test=accepted,diagnostic_evaluation=not accepted,
        actual_windows=windows,actual_samples=windows*30001,cold_target_replay_all_samples_equal=True,
        independent_counts=dict(TP=1,FP=0,FN=0,TN=256),historical_counts=dict(TP=1,FP=0,FN=0,TN=7))


def job():
    return dict(kind='axone_windows_owned_worker_result',schema_version=1,
        ownership_scope='bound_windows_worker_job',all_processes_closed=True,execution='completed',
        validity='valid',returncode=0,child_resumed=True,descendants_terminated=False,
        loaded_native_files_captured_by_this_wrapper=False)


class MainEvaluationPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def test_all_three_actual_window_counts_are_supported(self):
        for n in (283,300,317):p.outcome_scope(result(windows=n))

    def test_calibration_does_not_promote_incomplete_training(self):
        for training in (True,False):
            for confirmed in (True,False):p.outcome_scope(result(training,confirmed))
        r=result(False,True);r.update(classifier_accepted_before_test=True,diagnostic_evaluation=False)
        with self.assertRaisesRegex(RuntimeError,'diagnostic_scope'):p.outcome_scope(r)

    def test_integer_flags_do_not_replace_booleans(self):
        for field in ('source_training_complete','classifier_accepted_before_test','diagnostic_evaluation'):
            r=result();r[field]=int(r[field])
            with self.assertRaises(RuntimeError):p.outcome_scope(r)

    def test_missing_window_is_not_a_complete_evaluation(self):
        r=result();r['actual_windows']-=1;r['actual_samples']=r['actual_windows']*30001
        with self.assertRaisesRegex(RuntimeError,'complete_windows'):p.outcome_scope(r)

    def test_missing_sample_is_not_a_complete_evaluation(self):
        r=result();r['actual_samples']-=1
        with self.assertRaisesRegex(RuntimeError,'complete_windows'):p.outcome_scope(r)

    def test_cold_replay_failure_is_preserved(self):
        r=result();r['cold_target_replay_all_samples_equal']=False
        with self.assertRaisesRegex(RuntimeError,'complete_windows'):p.outcome_scope(r)

    def test_confusion_inventory_requires_exact_panel(self):
        for panel in ('independent_counts','historical_counts'):
            r=result();r[panel]['TN']-=1
            with self.assertRaisesRegex(RuntimeError,'confusion_inventory'):p.outcome_scope(r)

    def test_negative_or_boolean_confusion_counts_are_rejected(self):
        for value in (-1,True):
            r=result();r['independent_counts']['FP']=value
            with self.assertRaisesRegex(RuntimeError,'confusion_inventory'):p.outcome_scope(r)

    def test_two_targets_cannot_replace_a_foil(self):
        for panel in ('independent_counts','historical_counts'):
            r=result();r[panel]['TP']+=1;r[panel]['TN']-=1
            with self.assertRaisesRegex(RuntimeError,'independent_panel'):p.outcome_scope(r)

    def test_reader_retry_requires_explicit_later_number(self):
        p.analysis_number(False,1);p.analysis_number(True,2);p.analysis_number(True,99)
        for only,number in [(True,1),(False,2),(True,0),(True,100),(True,True),(1,2)]:
            with self.assertRaisesRegex(RuntimeError,'analysis_number'):p.analysis_number(only,number)

    def test_closed_successful_reader_is_accepted(self):
        p.checked_reader_job(job())

    def test_forced_compiler_helper_closure_cannot_admit_a_reader(self):
        r=job();r.update(execution='descendants_remaining',descendants_terminated=True)
        with self.assertRaisesRegex(RuntimeError,'without_native_replay'):p.checked_reader_job(r)

    def test_incomplete_or_failed_reader_job_is_rejected(self):
        changes=[('all_processes_closed',False),('returncode',1),('validity','invalid_or_incomplete'),
            ('execution','timeout'),('child_resumed',False),('ownership_scope','unbound'),
            ('loaded_native_files_captured_by_this_wrapper',True)]
        for name,value in changes:
            r=job();r[name]=value
            with self.assertRaisesRegex(RuntimeError,'without_native_replay'):p.checked_reader_job(r)

    def test_metadata_and_free_disk_limits_are_independent(self):
        self.assertIsNone(p.guard_reason(p.META-p.MARGIN-1,1024,1024))
        self.assertEqual(p.guard_reason(p.META-p.MARGIN,1024,1024),'main_eval_pipeline_metadata_threshold')
        self.assertEqual(p.guard_reason(0,1023,1024),'main_eval_pipeline_free_disk_threshold')

    def test_overlapping_metadata_paths_are_counted_once(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);child=root/'child';child.mkdir();(child/'value').write_bytes(b'12345')
            self.assertEqual(p.tree_bytes([root,child,child/'value']),5)

    def test_a_missing_old_reader_closure_blocks_reader_recovery(self):
        with tempfile.TemporaryDirectory() as name:
            data=Path(name);folder=data/'Experiments/pipeline-ae-unit/reader-job';folder.mkdir(parents=True)
            with self.assertRaisesRegex(RuntimeError,'unresolved_prior_reader'):p.require_closed_readers(data,'ae-unit')
            previous=job();previous['all_processes_closed']=False
            (folder/'result.json').write_text(json.dumps(previous))
            with self.assertRaisesRegex(RuntimeError,'unresolved_prior_reader'):p.require_closed_readers(data,'ae-unit')
            (folder/'result.json').write_text(json.dumps(job()))
            p.require_closed_readers(data,'ae-unit')

    def test_existing_primary_is_not_released_by_source_change(self):
        with tempfile.TemporaryDirectory() as name:
            directory=Path(name)
            binding=dict(case_id='unit_case',native_pointer=dict(manifest_sha256='1'*64),archive=dict(raw_sha256='2'*64))
            path=claims.acquire(directory,'unit_case',binding,'a'*40,'ae-unit-01')
            self.assertEqual(claims.existing(directory,'unit_case',binding,'a'*40,'ae-unit-01'),path)
            with self.assertRaisesRegex(ValueError,'already_claimed_no_retry'):
                claims.acquire(directory,'unit_case',binding,'b'*40,'ae-unit-02')
            with self.assertRaisesRegex(ValueError,'not_the_same_attempt'):
                claims.existing(directory,'unit_case',binding,'b'*40,'ae-unit-02')

    def test_unit_analysis_requires_original_recovered_lineage(self):
        source=Path(__file__).resolve().parents[3]
        fixture=json.loads((source/(p.h.BASE+'P6/recovered-parent-fixture-v1.json')).read_bytes())
        binding=fixture['binding'];selected=binding['case_id']
        c=SimpleNamespace(config=dict(training_binding=binding),source=source,
            condition=dict(input_fingerprint_sha256=binding['source_input_fingerprint_sha256']))
        native=dict(pointer=dict(manifest=dict(sha256='9'*64)))
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_evaluation import lineage_parents
        original,analysis=lineage_parents(binding)
        r=result();r.update(kind='axone_main_evaluation_analysis',analysis_complete=True,native_execution_verified=True,
            classification_evaluated=True,model_executed=False,case_id=selected,native_manifest_sha256='9'*64,
            parent_native_manifest_sha256=binding['native_pointer']['manifest_sha256'],
            parent_analysis_manifest_sha256=binding['analysis_pointer']['manifest_sha256'],
            original_training_native_manifest_sha256=original,original_training_analysis_manifest_sha256=analysis,
            training_parent_provenance='physical_reconstruction_v1',source_training_complete=binding['training_complete'],
            source_training_state=binding['training_state'],source_input_fingerprint_sha256=c.condition['input_fingerprint_sha256'],
            producer_sha256=p.record(source/(p.h.SCRIPTS+'Analyze-Server15MainEvaluation.py'))['sha256'])
        p.checked_analysis(r,c,native,selected)
        altered=deepcopy(r);altered['original_training_native_manifest_sha256']=r['parent_native_manifest_sha256']
        with self.assertRaisesRegex(RuntimeError,'analysis_parent_or_producer'):p.checked_analysis(altered,c,native,selected)


if __name__=='__main__':unittest.main()
