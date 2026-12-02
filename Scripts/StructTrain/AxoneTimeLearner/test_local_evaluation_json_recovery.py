"""Recovery lineage and claim separation; no neuronal execution."""
from copy import deepcopy
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import all_span_local_evaluation as e
import main_evaluation_claim as claims
from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as control


class JsonRecovery(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.binding={'case_id':'span25_uniform_managed','native_pointer':{'manifest_sha256':'a'*64},
                      'archive':{'raw_sha256':'b'*64}}

    def test_explicit_revision_separates_claims_without_releasing_previous_key(self):
        case=self.binding['case_id']
        old,old_identity=claims.primary_identity(case,self.binding,e.RECOVERY['previous_protocol_id'])
        new,new_identity=claims.primary_identity(case,self.binding,e.PROTOCOL)
        self.assertNotEqual(old,new)
        old_identity.pop('protocol_id');new_identity.pop('protocol_id')
        self.assertEqual(old_identity,new_identity)
        self.assertTrue(e.RECOVERY['previous_claims_retained'])

    def test_recovery_keeps_uncertainty_and_does_not_repeat_training(self):
        self.assertEqual(e.RECOVERY['cancelled_worker_cases'],10)
        self.assertEqual(e.RECOVERY['interruption_reason'],'coordinator_private_commit_threshold')
        self.assertFalse(e.RECOVERY['previous_native_result_complete'])
        self.assertFalse(e.RECOVERY['previous_independent_evaluation_audit_complete'])
        self.assertTrue(e.RECOVERY['previous_test_started'])
        self.assertTrue(e.RECOVERY['fresh_calibration_required'])
        self.assertFalse(e.RECOVERY['previous_calibration_counted_as_new_execution'])
        self.assertFalse(e.RECOVERY['repeat_training'])
        self.assertFalse(e.RECOVERY['scientific_design_changed'])

    def test_missing_recovery_cannot_be_runtime_design(self):
        with self.assertRaisesRegex(RuntimeError,'recovery_lineage_changed'):e.validate({}, {}, {})

    def test_recovery_is_retained_in_runtime_projection(self):
        source={'implementation_recovery':deepcopy(e.RECOVERY)}
        projected=e.source_projection(source)
        self.assertEqual(projected['implementation_recovery'],e.RECOVERY)

    def test_new_compiled_control_requires_explicit_source(self):
        with self.assertRaisesRegex(RuntimeError,'exact_source_required'):
            control.control_summary({},control_root_commit=None)

    def test_existing_v4_claim_survives_a_new_commit_and_v5_dispatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            registry=Path(temporary);case=self.binding['case_id']
            previous=claims.acquire(registry,case,self.binding,'a'*40,'old-v4',e.RECOVERY['previous_protocol_id'])
            before=previous.read_bytes()
            with self.assertRaisesRegex(ValueError,'already_claimed_no_retry'):
                claims.acquire(registry,case,self.binding,'b'*40,'new-commit-v4',e.RECOVERY['previous_protocol_id'])
            current=claims.acquire(registry,case,self.binding,'b'*40,'explicit-v5',e.PROTOCOL)
            self.assertNotEqual(previous,current)
            self.assertEqual(previous.read_bytes(),before)
            with self.assertRaisesRegex(ValueError,'already_claimed_no_retry'):
                claims.acquire(registry,case,self.binding,'c'*40,'second-v5',e.PROTOCOL)

    def test_cancelled_native_cannot_be_relabelled_complete_in_recovery(self):
        recovery=deepcopy(e.RECOVERY);recovery['previous_native_result_complete']=True
        with self.assertRaisesRegex(RuntimeError,'recovery_lineage_changed'):
            e.validate({'implementation_recovery':recovery},{},{})


if __name__=='__main__':unittest.main()
