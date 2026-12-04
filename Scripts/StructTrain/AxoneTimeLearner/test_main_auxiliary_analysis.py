"""Server-only provenance mutations against a real closed auxiliary audit."""
from copy import deepcopy
from pathlib import Path
import os
import socket
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h


class AuxiliaryAnalysisProvenance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        cls.source=Path(r'C:\Projects\nmsdk-axone-sdks\e050760b')
        sys.path.insert(0,str(cls.source))
        cls.seal=h.load('auxiliary_test_archive',cls.source/h.SCRIPTS/'Seal-Server15Attempt.py')
        cls.parent=h.native_case(cls.data,cls.data/'Seals/am-e050760b-014-01/pointer.archive.json',cls.seal,'training')
        cls.path=cls.data/'Seals/am-e050760b-014-01-analysis-02/pointer.archive.json'
        cls.result=h.read(cls.data/'Experiments/am-e050760b-014-01-analysis-02/result.json')

    def test_actual_closed_auxiliary_audit_retains_the_negative_training_outcome(self):
        checked=h.training_analysis(self.data,self.path,self.seal,self.parent)
        self.assertEqual(checked['result']['training']['state'],'InvalidObservation')
        self.assertFalse(checked['result']['model_executed'])

    def reject(self,mutate,reason):
        result=deepcopy(self.result);mutate(result)
        with self.assertRaisesRegex(RuntimeError,reason):h.verify_auxiliary_analysis(self.source,self.parent,result)

    def test_mutable_producer_reference_is_refused(self):
        self.reject(lambda r:r['auxiliary_analysis_producer'].update(root_commit='HEAD'),'exact_commits_required')

    def test_mutable_registration_reference_is_refused(self):
        self.reject(lambda r:r['auxiliary_analysis_producer'].update(registration_bin_commit='main'),'exact_commits_required')

    def test_relabelled_producer_hash_is_refused(self):
        self.reject(lambda r:r.update(producer_sha256='0'*64),'auxiliary_analysis_scope')

    def test_wrong_published_producer_size_is_refused(self):
        self.reject(lambda r:r['auxiliary_analysis_producer'].update(bytes=1),'producer_changed')

    def test_unrelated_dependency_is_refused(self):
        self.reject(lambda r:r['auxiliary_analysis_producer']['dependency'].update(workspace_path=h.SCRIPTS+'main_capacity.py'),
            'registration_changed')

    def test_changed_frozen_dependency_hash_is_refused(self):
        self.reject(lambda r:r['auxiliary_analysis_producer']['dependency'].update(sha256='0'*64),'registration_changed')

    def test_original_protocol_cannot_be_claimed_modified(self):
        self.reject(lambda r:r['auxiliary_analysis_producer'].update(original_native_protocol_modified=True),'auxiliary_analysis_scope')

    def test_original_failure_cannot_be_promoted(self):
        self.reject(lambda r:r['auxiliary_analysis_producer'].update(original_failure_promoted=True),'auxiliary_analysis_scope')

    def test_another_registration_path_is_refused(self):
        self.reject(lambda r:r['auxiliary_analysis_producer'].update(registration_workspace_path='other.json'),
            'auxiliary_registration_path')


if __name__=='__main__':unittest.main(verbosity=2)
