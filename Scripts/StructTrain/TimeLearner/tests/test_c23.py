"""Prespecified C23 admission accounting, synthetic examples."""
import unittest
from .. import allocate_c23 as a


class TestC23(unittest.TestCase):
    def predictions(self):
        p={m:dict(training='0.1 0.2 1',settings='x') for m in (*a.PRIMARY,*a.SECONDARY)}
        p['A-route']['collision']='0 27 100 200 527'
        p['D-split'].update(same='D-S',rule=['0']*16)
        return p

    def test_no_transfer(self):
        p=self.predictions()
        actual,ref=a.selection(p)
        self.assertEqual(list(a.PRIMARY),actual)
        self.assertEqual(set(a.SECONDARY),set(ref))
        p['D-split']['settings']='changed'
        with self.assertRaisesRegex(ValueError,'equivalence'):a.selection(p)

    def test_accept_transfer(self):
        p=self.predictions()
        d=p['D-split']
        del d['same']
        d['rule'][6]='1'
        d['position']='21 50 0 -1'
        actual,ref=a.selection(p)
        self.assertIn('D-split',actual)
        self.assertNotIn('D-split',ref)
        p['A-route']['settings']='different'
        with self.assertRaisesRegex(ValueError,'structural fit'):a.selection(p)

    def test_collision(self):
        p=self.predictions()
        p['A-route']['collision']='3 27 100 200 527'
        self.assertNotIn('A-joint',a.selection(p)[0])
        p['A-joint']['accepted']='0.14'
        self.assertIn('A-joint',a.selection(p)[0])
