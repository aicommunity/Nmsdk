"""Partition leakage, early responses and representability of the new rule."""
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import unittest

from Scripts.StructTrain.TimeLearner.dendr_evaluation import phase_patterns,threshold_from_peaks,PHASES
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


def rows(foil=1.,early=0.,late=2.):
    return [dict(sample_id='matrix_0',label='target',whole_maximum=max(early,late),
        early_maximum=early,post_last_maximum=late)]+[
        dict(sample_id=f'cal_{i:03}',label='foil',whole_maximum=foil) for i in range(16)]


class EvaluationProtocol(unittest.TestCase):
    def test_all_ten_real_corpora_keep_exact_partitions_and_317_window_bound(self):
        root=Path(os.environ['TIMELEARNER_DENDR2_CORPUS_ROOT'])
        for span in (25,50,100,200,480):
            for f in (2000,20000):
                corpus=json.loads((root/f'span{span}-f{f}.json').read_bytes())
                with self.subTest(span=span,frequency=f):
                    by_phase={p:phase_patterns(corpus,p) for p in PHASES}
                    self.assertEqual(sum(map(len,by_phase.values())),317)
                    cal={r['id'] for r in by_phase['characterisation'][1:]}
                    test={r['id'] for r in by_phase['Test'][1:]}
                    historical={r['id'] for r in by_phase['Historical'][1:]}
                    self.assertFalse(cal&test or cal&historical or test&historical)
                    self.assertEqual(cal,{f'cal_{i:03}' for i in range(16)})
                    self.assertEqual(test,{f'test_{i:03}' for i in range(256)})

    def test_missing_Cal_row_cannot_be_substituted_by_a_Test_row(self):
        data=json.loads((Path(os.environ['TIMELEARNER_DENDR2_CORPUS_ROOT'])/'span480-f2000.json').read_bytes())
        next(r for r in data['patterns'] if r['id']=='cal_000')['group']='Test'
        with self.assertRaisesRegex(EvidenceError,'partition_cardinality'):phase_patterns(data,'characterisation')

    def test_strict_gap_uses_all_Cal_foils(self):
        values=rows();values[-1]['whole_maximum']=1.5
        result=threshold_from_peaks(values)
        self.assertEqual(result['threshold'],1.75)
        self.assertFalse(result['Test_used'])
        self.assertEqual(result['maximum_candidates'],1)

    def test_early_target_peak_prevents_false_positive_calibration(self):
        self.assertEqual(threshold_from_peaks(rows(early=2.1))['status'],'nonseparable')

    def test_equal_or_higher_foil_peak_is_not_separated_with_an_epsilon(self):
        for peak in (2.,3.):
            self.assertIsNone(threshold_from_peaks(rows(foil=peak))['threshold'])

    def test_adjacent_floats_do_not_create_an_unrepresentable_midgap(self):
        self.assertEqual(threshold_from_peaks(rows(foil=1.,late=math.nextafter(1.,2.)))['status'],'unresolved')

    def test_Test_or_historical_identity_cannot_enter_the_threshold_rule(self):
        for identity in ('test_000','matrix_1'):
            values=rows();values[-1]['sample_id']=identity
            with self.assertRaisesRegex(EvidenceError,'Cal_only'):threshold_from_peaks(values)


if __name__=='__main__':unittest.main()
