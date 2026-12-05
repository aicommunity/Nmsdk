"""Server checks using both sealed retained Train graphs; no model execution."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import unittest

sys.path[:0]=[str(Path(__file__).resolve().parents[3]),str(Path(__file__).parent)]
from Scripts.StructTrain.AxoneTimeLearner import main_retained_training_parent as r
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_audit as audit
from Scripts.StructTrain.AxoneTimeLearner import main_recovered_evaluation as recovered
import main_evaluation_claim as claims


class RetainedParents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.source=Path(os.environ['AXONE_MAIN_PHASE_SOURCE_ROOT']).resolve(strict=True)
        cls.seal=r.h.load('retained_test_seal',cls.source/r.h.SCRIPTS/'Seal-Server15Attempt.py')
        cls.entries=r.collect(Path(r'C:\Projects\nmsdk-axone-timelearner'),
            Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),cls.seal)
        fixtures=Path(os.environ['AXONE_RETAINED_FIXTURES_OUTPUT']);fixtures.mkdir()
        cls.fixtures=[]
        for selected,entry in cls.entries.items():
            value=r.admission_fixture(entry);cls.fixtures.append(value)
            (fixtures/(selected+'.json')).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')

    def check(self,f):
        r.validate_metadata(*(f[k] for k in ('binding','native','analysis','checked','archive')))

    def reject(self,mutate):
        for original in self.fixtures:
            f=deepcopy(original);mutate(f)
            with self.assertRaises((RuntimeError,KeyError)):self.check(f)

    def test_both_real_graphs_keep_observed_exact_without_native_promotion(self):
        self.assertEqual(len(self.entries),2)
        for f in self.fixtures:
            self.check(f);self.assertTrue(f['binding']['training_complete'])
            self.assertFalse(f['native']['status']['native_checks_passed'])
            self.assertFalse(f['binding']['training_native_execution_verified'])

    def test_finite_cases_only(self):self.reject(lambda f:f['binding'].update(case_id='another_case'))
    def test_cannot_promote_original_native(self):self.reject(lambda f:f['native']['status'].update(native_checks_passed=True))
    def test_cannot_claim_original_capture(self):self.reject(lambda f:f['binding'].update(training_native_execution_verified=True))
    def test_cannot_remove_diagnostic_scope(self):self.reject(lambda f:f['binding'].update(diagnostic_due_to_parent_capture=False))
    def test_cannot_substitute_native(self):self.reject(lambda f:f['native']['manifest'].update(sha256='0'*64))
    def test_cannot_substitute_reader(self):self.reject(lambda f:f['analysis']['manifest'].update(sha256='0'*64))
    def test_cannot_claim_new_training(self):self.reject(lambda f:f['binding']['retained_evidence'].update(new_training=True))
    def test_cannot_claim_reconstruction(self):self.reject(lambda f:f['binding']['retained_evidence'].update(model_reconstructed=True))
    def test_cannot_claim_missing_inner_snapshot(self):self.reject(lambda f:f['checked']['input_bundle'].update(original_inner_after_present=True))
    def test_cannot_change_training_outcome(self):self.reject(lambda f:f['binding'].update(training_complete=False))
    def test_cannot_change_archive(self):self.reject(lambda f:f['archive'].update(sha256='0'*64))
    def test_cannot_change_reader_producer(self):self.reject(lambda f:f['checked'].update(producer_sha256='0'*64))
    def test_cannot_attest_training(self):self.reject(lambda f:f['archive'].update(training_attested=True))

    def test_permanent_p6_identity_remains_original_training(self):
        for f in self.fixtures:
            b=f['binding'];_,identity=claims.primary_identity(b['case_id'],b)
            self.assertEqual(identity['training_native_manifest_sha256'],r.CASES[b['case_id']][1])
            self.assertEqual(recovered.lineage_parents(b),(r.CASES[b['case_id']][1],r.CASES[b['case_id']][2]))

    def test_confirmed_calibration_cannot_accept_capture_unknown_train(self):
        study=dict(source_training_complete=True,source_training_native_execution_verified=False,calibration_complete=True,
            classifier_accepted_before_test=False,diagnostic_evaluation=True)
        lock=dict(training_complete=True,training_native_execution_verified=False,calibration_complete=True,
            classifier_accepted_before_test=False,diagnostic_evaluation=True)
        self.assertFalse(audit.audit_acceptance(study,lock,True,dict(confirmed=True),training_native_verified=False))
        study['classifier_accepted_before_test']=True;lock['classifier_accepted_before_test']=True
        with self.assertRaisesRegex(RuntimeError,'false_pretest_acceptance'):
            audit.audit_acceptance(study,lock,True,dict(confirmed=True),training_native_verified=False)

    def test_all_training_capture_calibration_acceptance_states(self):
        for trained in (False,True):
            for captured in (False,True):
                for confirmed in (False,True):
                    accepted=trained and captured and confirmed
                    lock=dict(training_complete=trained,training_native_execution_verified=captured,calibration_complete=confirmed,
                        classifier_accepted_before_test=accepted,diagnostic_evaluation=not accepted)
                    study=dict(lock,source_training_complete=trained,source_training_native_execution_verified=captured)
                    self.assertIs(audit.audit_acceptance(study,lock,trained,dict(confirmed=confirmed),
                        training_native_verified=captured),accepted)
                    study['source_training_native_execution_verified']=not captured
                    with self.assertRaisesRegex(RuntimeError,'parent_capture_status_changed'):
                        audit.audit_acceptance(study,lock,trained,dict(confirmed=confirmed),training_native_verified=captured)


if __name__=='__main__':unittest.main()
