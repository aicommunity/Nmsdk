"""Check complete posthoc scope using the committed eight-case configuration."""
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import unittest

SOURCE=Path(os.environ['AXONE_MECHANISM_SOURCE_ROOT']).resolve(strict=True)
SCRIPT=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalFeedbackMechanism.py'
spec=importlib.util.spec_from_file_location('feedback_mechanism_driver',SCRIPT)
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
CONFIG='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/analysis/P5-local-feedback-span200-v1.json'


class FeedbackMechanismDriver(unittest.TestCase):
    def setUp(self):self.value=json.loads((SOURCE/CONFIG).read_bytes())
    def test_committed_configuration_contains_every_local_outcome(self):self.assertEqual(len(driver.config_valid(self.value)),8)
    def test_missing_negative_outcome_is_refused(self):
        self.value['condition_ids'].pop()
        with self.assertRaisesRegex(RuntimeError,'all_eight'):driver.config_valid(self.value)
    def test_duplicate_cannot_fill_eight_outcomes(self):
        self.value['condition_ids'][-1]=self.value['condition_ids'][0]
        with self.assertRaisesRegex(RuntimeError,'all_eight'):driver.config_valid(self.value)
    def test_boolean_duration_is_refused(self):
        self.value['span_ms']=True
        with self.assertRaisesRegex(RuntimeError,'duration'):driver.config_valid(self.value)
    def test_analysis_cannot_enable_model_execution(self):
        self.value['new_model_execution_allowed']=True
        with self.assertRaisesRegex(RuntimeError,'configuration_scope'):driver.config_valid(self.value)
    def test_journal_analysis_cannot_claim_raw_waveform_reaudit(self):
        self.value['raw_waveforms_reaudited']=True
        with self.assertRaisesRegex(RuntimeError,'configuration_scope'):driver.config_valid(self.value)
    def test_threshold_cause_cannot_be_claimed_from_this_scope(self):
        self.value['threshold_cause_isolated']=True
        with self.assertRaisesRegex(RuntimeError,'configuration_scope'):driver.config_valid(self.value)
    def test_parent_pointer_cannot_escape_the_archive(self):
        self.value['training_native_pointer']='Seals/../../outside/pointer.archive.json'
        with self.assertRaisesRegex(RuntimeError,'pointer_member'):driver.config_valid(self.value)


if __name__=='__main__':unittest.main()
