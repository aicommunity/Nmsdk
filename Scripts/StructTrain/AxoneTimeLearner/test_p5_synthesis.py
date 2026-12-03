"""Mutations of the actual retained fifty-case data; no fabricated corpus."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import p5_synthesis as p


class P5Synthesis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=p.read(Path(os.environ['AXONE_P5_SYNTHESIS_TEST_DATA']))
        p.need(len(cls.data['rows'])==50,'actual_full_test_corpus')
    def setUp(self):self.rows=deepcopy(self.data['rows'])
    def test_01_all_actual_conditions_and_windows_remain_present(self):
        result=p.validate_rows(self.rows)
        self.assertEqual(result['conditions'],50);self.assertEqual(result['actual_training_windows'],5260)
        self.assertEqual(result['exact'],10);self.assertEqual(result['outside_tolerance'],40)
    def test_02_missing_negative_case_is_not_complete(self):
        self.rows.pop()
        with self.assertRaises(ValueError):p.validate_rows(self.rows)
    def test_03_duplicate_case_cannot_replace_another(self):
        self.rows[-1]=deepcopy(self.rows[0])
        with self.assertRaises(ValueError):p.validate_rows(self.rows)
    def test_04_relabelled_initial_condition_is_rejected(self):
        self.rows[0]['initial_state_id']='other'
        with self.assertRaises(ValueError):p.validate_rows(self.rows)
    def test_05_frozen_parameter_change_is_rejected(self):
        next(r for r in self.rows if r['variant']=='teacher_frozen')['final_ticks'][0]+=1
        with self.assertRaises(ValueError):p.validate_rows(self.rows)
    def test_06_reference_path_cannot_be_modified(self):
        self.rows[0]['final_ticks'][3]+=1
        with self.assertRaises(ValueError):p.validate_rows(self.rows)
    def test_07_nonfinite_metric_is_rejected(self):
        self.rows[0]['timing_interval_max_ms']=float('nan')
        with self.assertRaises(ValueError):p.validate_rows(self.rows)
    def test_08_training_cannot_be_relabelled_as_classification(self):
        self.rows[0]['classification_evaluated']=True
        with self.assertRaises(ValueError):p.validate_rows(self.rows)
    def test_09_incomplete_final_observation_cannot_supply_a_metric(self):
        c=deepcopy(self.data['metric_fixture']['captures']);c[-1]['observation']['sample_count']-=1
        with self.assertRaises(ValueError):p.metrics(c[:4],c[-4:])
    def test_10_plateau_extent_changes_the_timing_interval_error(self):
        c=deepcopy(self.data['metric_fixture']['captures']);before=p.metrics(c[:4],c[-4:])
        c[4]['observation']['peaks'][0]['plateau_end']+=.002;after=p.metrics(c[:4],c[-4:])
        self.assertGreater(after['timing_interval_max_ms'],before['timing_interval_max_ms']+1.9)
        self.assertEqual(after['amplitude_error_max_percent'],before['amplitude_error_max_percent'])


if __name__=='__main__':unittest.main()
