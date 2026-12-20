"""C17 schedule, independent controls and refusal bookkeeping."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from .. import allocate_c17 as a
from .. import guard_c17 as guard
from ..compare_c17 import check_prediction
from ..common_temporal_comparison import packet


class CheckC17(unittest.TestCase):
    def predictions(self):
        return {k:dict(collision='0',training='0.1 0.2 1',settings='0 4 3 2 1') for k in a.METHODS}

    def test_equivalent_call_may_be_omitted(self):
        pred=self.predictions()
        self.assertEqual(len(a.scheduled(pred)),9)
        self.assertNotIn('A-if',a.scheduled(pred))
        pred['A-if']['collision']='2'
        self.assertIn('A-if',a.scheduled(pred))

    def test_schedule_must_not_hide_difference(self):
        for key in ('training','accepted','settings','refused'):
            p=self.predictions()
            p['A-S'][key]='other'
            with self.assertRaisesRegex(ValueError,'equivalence'):
                a.scheduled(p)
        p=self.predictions()
        del p['A-RC']
        with self.assertRaisesRegex(ValueError,'missing'):
            a.scheduled(p)

    def test_parent(self):
        with patch.object(a,'sealed',return_value=(
                dict(design=a.PARENT,sealed='unrelated'),None,None)):
            with self.assertRaisesRegex(ValueError,'C16'):
                a.history(None)

    def test_guard_excluded_from_comparison(self):
        class Design:
            target=packet((20,80,400,520))
            test=(packet((20,380,420,520)),)
            calibration=()
        with tempfile.TemporaryDirectory() as f, patch.object(guard,'sealed',return_value=(None,Design,None)):
            with self.assertRaisesRegex(ValueError,'overlap'):
                guard.declare(Path(f))

    def test_refusal_stage_and_pair(self):
        item=dict(training_windows=2,error='packet_training_gap',pair=dict(high=.12,low=.13))
        pred=dict(training='0.13 0.12 5',refused='training gap')
        check_prediction(pred,item)
        with self.assertRaisesRegex(ValueError,'predicted peaks'):
            check_prediction(dict(pred,training='0.13 0.11 5'),item)
        with self.assertRaisesRegex(ValueError,'construction stage'):
            check_prediction(dict(refused='packet_training_gap'),item)

    def test_admission_constraint(self):
        item=dict(training_windows=51,error='',model=dict(stability=dict(high=.13,low=.12,limiter=1)))
        check_prediction(dict(training='0.12 0.13 1'),item)
        with self.assertRaisesRegex(ValueError,'limiting constraint'):
            check_prediction(dict(training='0.12 0.13 4'),item)
