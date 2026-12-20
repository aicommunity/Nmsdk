"""Fixed C22 comparisons on synthetic forecasts."""
import unittest
from .. import allocate_c22 as a


class C22(unittest.TestCase):
    def predictions(self):
        return {m:dict(training='0.1 0.2 1',settings='x') for m in (*a.PRIMARY,*a.SECONDARY)}

    def test_equivalent_controls(self):
        pred=self.predictions()
        pred['A-route']['collision']='0 27 100 200 527'
        pred['A-S']['training']='0.2 0.2 4'
        actual,ref=a.selection(pred)
        self.assertEqual(list(a.PRIMARY),actual)
        self.assertEqual(ref['A-joint'],'same proposal as A-route')
        pred['A-joint']['training']='0.3 0.2 4'
        with self.assertRaisesRegex(ValueError,'joint route'):a.selection(pred)

    def test_separation(self):
        pred=self.predictions()
        pred['D-early']=dict(refused='branch projection budget')
        pred['D-gap']['training']='0.1 0.1000000001 3'
        self.assertEqual(a.selection(pred)[0],list(a.PRIMARY)+['D-early','D-gap'])
        del pred['D-S']
        with self.assertRaisesRegex(ValueError,'missing predictions'):a.selection(pred)
