"""Server-only checks using the actual accepted ten physical archives."""
from copy import deepcopy
import os
from pathlib import Path
import socket
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import main_recovered_training as r
from Scripts.StructTrain.AxoneTimeLearner import main_canonical_phase as phase
from Scripts.StructTrain.AxoneTimeLearner import run_main_group_batch as batch


class RecoveredTrainProvenance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.source=Path(os.environ['AXONE_MAIN_PHASE_SOURCE_ROOT']).resolve(strict=True)
        cls.data=r.r.DATA;cls.seal=r.r.load_seal(cls.source)
        cls.rows=r.collect(cls.source,cls.data,cls.seal,cls.data/r.ANALYSIS)

    def test_all_ten_actual_archives_and_original_outcomes_are_accepted(self):
        self.assertEqual(r.admit_rows(self.source,self.data,self.rows)['recovered_cases'],10)
        self.assertEqual(sum(v['training_complete'] for v in self.rows),6)
        self.assertEqual(sum(v['presentations'] for v in self.rows),88)

    def test_remaining_queue_contains_fifty_canonical_and_two_hundred_heterogeneous(self):
        groups=batch.partitions(r.r.IDS);ids=[v for _,_,g in groups for v in g]
        self.assertEqual(len(groups),25);self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),phase.all_ids()-set(r.r.IDS))
        self.assertEqual(sum(len(g) for k,_,g in groups if k=='canonical'),50)

    def test_arbitrary_exclusions_are_refused(self):
        with self.assertRaisesRegex(RuntimeError,'only_accepted_ten'):batch.partitions(r.r.IDS[:-1])

    def test_missing_or_duplicate_recovery_is_refused(self):
        for rows in (self.rows[:-1],self.rows[:-1]+self.rows[:1]):
            with self.assertRaisesRegex(RuntimeError,'exact_ten'):r.validate_rows(rows)

    def test_invalid_observation_cannot_be_promoted(self):
        rows=deepcopy(self.rows);rows[0].update(state='Exact',training_complete=True)
        with self.assertRaisesRegex(RuntimeError,'original_outcome_changed'):r.validate_rows(rows)

    def test_dynamic_checkpoint_or_new_training_cannot_be_claimed(self):
        for key in ('new_training','dynamic_checkpoint','original_native_failure_promoted'):
            rows=deepcopy(self.rows);rows[0][key]=True
            with self.assertRaisesRegex(RuntimeError,'original_outcome_changed'):r.validate_rows(rows)

    def test_recovery_native_cannot_be_borrowed_for_another_case(self):
        rows=deepcopy(self.rows);rows[0]['native_case_id']=rows[1]['native_case_id']
        with self.assertRaisesRegex(RuntimeError,'case_evidence_changed'):r.validate_rows(rows)

    def test_original_negative_native_cannot_be_substituted(self):
        rows=deepcopy(self.rows);rows[0]['original_native_pointer']=rows[1]['original_native_pointer']
        with self.assertRaisesRegex(RuntimeError,'does_not_match_case'):r.admit_rows(self.source,self.data,rows)

    def test_missing_original_claim_proof_is_refused(self):
        rows=deepcopy(self.rows);rows[0]['primary_claim']=rows[1]['primary_claim']
        with self.assertRaisesRegex(RuntimeError,'does_not_match_case'):r.admit_rows(self.source,self.data,rows)

    def test_physical_archive_cannot_be_substituted(self):
        rows=deepcopy(self.rows);rows[0]['physical_archive']=rows[1]['physical_archive']
        with self.assertRaisesRegex(RuntimeError,'does_not_match_case'):r.admit_rows(self.source,self.data,rows)

    def test_changed_receiver_or_training_limits_are_refused(self):
        for key,value in (('frequency_hz',2000),('limits',{}),('receiver_reference',{})):
            rows=deepcopy(self.rows);rows[0]['scientific_identity'][key]=value
            with self.assertRaisesRegex(RuntimeError,'scientific_condition_changed'):r.admit_rows(self.source,self.data,rows)

    def ordinary_fixture(self):
        # Summary fixtures exercise only inventory rules, never archive admission.
        return [dict(case_id=i,state='OutsideTolerance',training_complete=False,presentations=1,
            native_pointer=dict(sha256=r.h.sha(('native-'+i).encode())),
            analysis_pointer=dict(sha256=r.h.sha(('analysis-'+i).encode())))
            for i in sorted(phase.canonical_ids()-set(r.r.IDS))]

    def test_summary_accepts_shared_recovery_parent_only_for_the_exact_ten(self):
        result=phase.summary(self.rows+self.ordinary_fixture())
        self.assertEqual(result['condition_count'],60);self.assertEqual(result['training_exact'],6)
        self.assertFalse(result['success_required_to_proceed'])

    def test_shared_direct_training_parent_is_still_refused(self):
        rows=self.ordinary_fixture();rows[1]['native_pointer']=rows[0]['native_pointer']
        with self.assertRaisesRegex(RuntimeError,'reused_parent'):phase.summary(self.rows+rows)

    def test_unknown_provenance_is_refused(self):
        rows=self.ordinary_fixture();rows[0]['provenance_kind']='pretend_recovery'
        with self.assertRaisesRegex(RuntimeError,'unknown_provenance'):phase.summary(self.rows+rows)


if __name__=='__main__':unittest.main(verbosity=2)
