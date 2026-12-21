"""Keep C34 restricted, preregistered and distinct from development."""
import unittest
from .. import allocate_c34 as p
from ..whole_cost import fields


class EighthsTests(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(len(p.PRIMARY),10)
        self.assertEqual(len(set(p.PRIMARY)),10)
        self.assertEqual(set(p.PRIMARY)-set(p.allocate_c33.PRIMARY),{'D-eighths'})
        self.assertEqual(set(p.NODES)-set(p.allocate_c33.NODES),{'D-eighths'})

    def test_refusal(self):
        self.assertEqual(p.eighths('refused packet_close_groups\n'),{'refused':'packet_close_groups'})
        log='placement 75 55 1 -2\nestimates 1.1 -1.6\nsteps 2\ninitial -0.02\ntraining 0.1 0.09 2'
        self.assertEqual(p.eighths(log)['refused'],'training gap')

    def test_extent(self):
        for tip,mid,sites,last in [(8,0,3,101),(-8,1,4,99),(0,-8,3,100),(-1,4,5,100)]:
            x=dict(length=100,tip_eighths=tip,middle_eighths=mid,resistance=688000000)
            a=fields('D-eighths',dict(request=x,stability={'proposals':2},baseline=21))
            self.assertEqual((a['non_nominal'],a['sites'],a['synapses'],a['cable_end']),(0,sites,24,last))
