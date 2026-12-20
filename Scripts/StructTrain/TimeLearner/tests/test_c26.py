"""C26. Restrict additional native runs to prespecified training differences."""
import unittest
from .. import allocate_c26 as a


class Schedule(unittest.TestCase):
    def setUp(self):
        p={m:{} for m in a.PRIMARY+tuple(a.SECONDARY)}
        p['D-first']=dict(stage=9,settings='same')
        p['D-S']=dict(settings='same')
        p['A-coupled']=dict(settings='x',training='0.1 0.2 1')
        p['A-route']=dict(p['A-coupled'],collision='0 1 2 3 4')
        self.p=p

    def test_equal(self):
        self.assertEqual(list(a.PRIMARY),a.selection(self.p)[0])
        self.p['A-route']['training']='0.2 0.3 1'
        with self.assertRaises(ValueError):a.selection(self.p)

    def test_differences(self):
        self.p['D-first']['position']='20 45 0 1'
        self.p['A-route']['settings']='y'
        self.assertEqual(list(a.PRIMARY)+list(a.SECONDARY),a.selection(self.p)[0])

    def test_collision(self):
        self.p['D-first']=dict(stage=8,training='0.01 0.02 2')
        self.p['A-route']['collision']='2 1 2 3 4'
        self.assertEqual(list(a.PRIMARY)+list(a.SECONDARY),a.selection(self.p)[0])
        self.p['D-full']=dict(training='0.01 0.02 1')
        self.assertEqual(list(a.PRIMARY)+['A-route'],a.selection(self.p)[0])
