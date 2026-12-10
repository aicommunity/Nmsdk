"""Locked Test dispatch safety; all fixtures are compact metadata, no DATA readers."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch
import unittest
from Scripts.StructTrain.TimeLearner.dendr_finite_Test_queue import TestManager,check_result

class FiniteTestQueue(unittest.TestCase):
    def source(self):
        q=dict(condition_id='cell',frequency_hz=2000,preTest_lock={'sha256':'lock'},variant_proposal={'sha256':'proposal'},Cal_result={'sha256':'Cal'},physical_model={'sha256':'model'})
        r=dict(kind='dendr_timelearner2_locked_Test_result',schema_version=1,condition_id='cell',frequency_hz=2000,
            preTest_lock=q['preTest_lock'],variant_proposal=q['variant_proposal'],Cal_result=q['Cal_result'],frozen_model=q['physical_model'],
            new_physical_windows=266,Cal_physical_windows=17,total_evaluation_physical_windows=283,
            scientific_trains=0,threshold_or_variant_changed=False,original_Train_or_Cal_changed=False,
            diagnostic_training=True,calibration_success=False,cold_replay=dict(identical_complete_target_trace=False))
        return q,r

    def test_valid_negative_recognition_or_replay_does_not_disappear(self):
        q,r=self.source();summary=check_result(r,q)
        self.assertFalse(summary['calibration_success']);self.assertFalse(summary['cold_replay']['identical_complete_target_trace'])

    def test_changed_threshold_sources_cannot_be_retained_as_this_Test(self):
        q,r=self.source()
        for field in ('preTest_lock','variant_proposal','Cal_result','frozen_model'):
            changed=deepcopy(r);changed[field]={'sha256':'other'}
            with self.subTest(field=field),self.assertRaisesRegex(Exception,'source_changed'):check_result(changed,q)

    def test_incomplete_or_excessive_physical_windows_are_rejected(self):
        q,r=self.source()
        for fields in [dict(new_physical_windows=265),dict(new_physical_windows=267),dict(total_evaluation_physical_windows=318),dict(Cal_physical_windows=18)]:
            changed=dict(r,**fields)
            with self.subTest(fields=fields),self.assertRaisesRegex(Exception,'budget_or_immutable'):check_result(changed,q)
        complete=dict(r,Cal_physical_windows=51,total_evaluation_physical_windows=317)
        self.assertEqual(check_result(complete,q)['total_evaluation_physical_windows'],317)

    def test_Worker4_never_receives_20000_Test(self):
        m=object.__new__(TestManager);m.cleanup={};m.jobs={};m.entries={'cell-f20000':dict(selection_row=dict(frequency_hz=20000))};m.prepare=Mock()
        m.schedule_Test({'Worker4':{}});m.prepare.assert_not_called()

    def test_existing_frequency_job_is_never_prepared_again(self):
        m=object.__new__(TestManager);m.jobs={'actual':dict(key='cell-f2000')}
        with patch('Scripts.StructTrain.TimeLearner.dendr_finite_Test_queue.stage_Test') as stage:
            m.prepare('cell-f2000','M40');stage.assert_not_called()

    def test_changed_persisted_dispatch_cannot_create_another_packet(self):
        import json
        with TemporaryDirectory() as directory:
            m=object.__new__(TestManager);m.root=Path(directory);p=m.root/'runs/study-control/Test-dispatch-intents';p.mkdir(parents=True)
            m.jobs={};m.entries={'cell-f2000':dict(selection_row=dict(condition_id='cell',frequency_hz=2000))}
            m.proposal_reference={};m.lock_reference={};m.campaign='same-campaign'
            (p/'cell-f2000.json').write_text(json.dumps(dict(inventory_key='cell-f2000',worker_host='Elder',variant_proposal={},campaign=m.campaign,preTest_lock={})))
            with patch('Scripts.StructTrain.TimeLearner.dendr_finite_Test_queue.stage_Test') as stage:
                with self.assertRaisesRegex(Exception,'existing_host_binding_changed'):m.prepare('cell-f2000','M40')
                stage.assert_not_called()
