"""No response-based assignment or exposure of missing panels."""
import unittest
from .. import allocate_c27 as a
from ..prospective_reserve import contrast


class Schedule(unittest.TestCase):
    def setUp(self):
        p={m:{} for m in a.PRIMARY+tuple(a.SECONDARY)}
        p['D-first']=dict(stage=9,settings='same')
        p['D-S']=dict(settings='same',training='a')
        p['D-scale']=dict(p['D-S'])
        p['A-coupled']=dict(settings='x',training='0.1 0.2 1')
        p['A-route']=dict(p['A-coupled'],collision='0 1 2 3 4')
        self.p=p

    def test_equal(self):
        self.assertEqual(list(a.PRIMARY),a.selection(self.p)[0])
        self.p['D-scale']['training']='b'
        with self.assertRaises(ValueError):a.selection(self.p)

    def test_differences(self):
        self.p['D-first']['position']='20 45 0 1'
        self.p['D-scale']['settings']='changed'
        self.p['A-route']['settings']='y'
        methods,other=a.selection(self.p)
        self.assertEqual(set(self.p),set(methods))
        self.assertFalse(other)

    def test_unmatched(self):
        self.assertEqual(contrast(None,[None,'A-full'])['status'],'no joint admission')
