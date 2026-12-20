"""C21 selection and routing without any research stimuli."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import unittest
from .. import allocate_c21 as a
from .. import packet_family_study as s


class Series(unittest.TestCase):
    def predictions(self):
        return {m:dict(training='0.1 0.2 1',settings='x') for m in a.METHODS}

    def test_primary_unchanged(self):
        pred=self.predictions()
        pred['A-route']['collision']='0 27 100 200 527'
        actual,other=a.selection(pred)
        self.assertEqual(actual,list(a.PRIMARY))
        self.assertEqual(other['A-joint'],'same proposal as A-route')
        pred['A-edges']['settings']='changed'
        with self.assertRaises(ValueError):
            a.selection(pred)

    def test_divergent_intervention(self):
        pred=self.predictions()
        pred['A-route']['collision']='5 27 100 200 527'
        pred['D-RC']={'refused':'branch projection budget'}
        pred['A-joint']['training']='0.2 0.2 1'
        actual,other=a.selection(pred)
        self.assertIn('D-gap',actual)
        self.assertIn('A-joint',actual)
        self.assertNotIn('D-gap',other)

    def test_mode_is_axonal(self):
        q=s.packet((20,70,260,520))
        d=SimpleNamespace(target=q,calibration=[q]*17)
        cfg=dict(methods=['A-route','D-route'],design='a',sealed='z',binary='x')
        with patch.object(s,'sealed',return_value=(dict(design='a',sealed='z'),d,None)), \
                patch.object(s,'read',return_value=cfg):
            with self.assertRaisesRegex(ValueError,'wrong A273'):
                s.job(Path('.'),'D-route','train')
            job=s.job(Path('.'),'A-route','train')
            self.assertEqual(job['baseline'],7)
            self.assertFalse(job['inputs'] or job['model'])

    def test_parent(self):
        with patch.object(a,'sealed',return_value=({'design':'old','sealed':'no'},None,None)):
            with self.assertRaisesRegex(ValueError,'requires C20'):
                a.history(Path('.'))
