import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch
from Scripts.StructTrain.TimeLearner import dendr_runtime_resource_hold as hold
from Scripts.StructTrain.TimeLearner.dendr_finite_matrix_queue import Manager,parallel_admission_ready
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError

class RuntimeResourceHold(unittest.TestCase):
    def test_primary_2000_never_reads_or_changes_hold(self):
        context=Mock();self.assertTrue(hold.training_allowed(context,2000));context.checked.assert_not_called()

    def values(self,root):
        p=root/hold.HOLD;p.parent.mkdir(parents=True);p.write_text('{}')
        h=dict(kind='dendr_timelearner2_Train_runtime_resource_hold',schema_version=1,frequency_hz=20000,
            method_conditions_removed=0,native_memory_ceiling_bytes=16*1024**3,Train_wall_ceiling_seconds=86400,
            closed_failure_audits=[dict(ref=n) for n in range(3)])
        a=dict(execution='completed',validity='valid',native_model_calls=0,complete_scientific_result_recoverable_without_Train=False,
            publication=dict(packing=dict(verification=dict(all_original_bytes_verified=True)),restoration=dict(source_archive_modified=False)))
        c=Mock();c.checked.return_value=root
        return c,h,a

    def test_absent_hold_keeps_previous_admission(self):
        with TemporaryDirectory() as d:
            c=Mock();c.checked.return_value=Path(d);self.assertTrue(hold.training_allowed(c,20000))

    def test_retained_actual_failures_hold_new_20000_Train(self):
        with TemporaryDirectory() as d:
            c,h,a=self.values(Path(d))
            with patch.object(hold,'resolve',return_value=Path('object')),patch.object(hold,'load',side_effect=[{},h,a,a,a]):
                self.assertFalse(hold.training_allowed(c,20000))

    def test_forged_limits_or_unverified_audit_cannot_release_hold(self):
        for mode in ('limit','audit'):
            with self.subTest(mode=mode),TemporaryDirectory() as d:
                c,h,a=self.values(Path(d))
                if mode=='limit':h['native_memory_ceiling_bytes']*=2
                else:a['publication']['packing']['verification']['all_original_bytes_verified']=False
                with patch.object(hold,'resolve',return_value=Path('object')),patch.object(hold,'load',side_effect=[{},h,a,a,a]):
                    with self.assertRaises(EvidenceError):hold.training_allowed(c,20000)

    def manager(self,result):
        m=object.__new__(Manager);m.remote=Mock(return_value=result);m.event=Mock();m.submit=Mock()
        m.train_frequency_admitted=Mock(return_value=False)
        d=dict(job_id='held',worker_host='M40',phase='Train',frequency_hz=20000,state='known',submitted={})
        return m,d

    def test_only_unstarted_work_is_held_without_occupying_host(self):
        m,d=self.manager(dict(state='not_started'));m.advance(d)
        self.assertEqual(d['state'],'held_runtime_qualification');m.submit.assert_not_called()
        self.assertTrue(parallel_admission_ready('M40',{'held':d},dict(held=[]),{}))

    def test_live_original_native_is_observed_and_never_held_or_cancelled(self):
        m,d=self.manager(dict(state='live'));m.advance(d)
        self.assertEqual(d['state'],'live');m.train_frequency_admitted.assert_not_called();m.submit.assert_not_called()

if __name__=='__main__':unittest.main()
