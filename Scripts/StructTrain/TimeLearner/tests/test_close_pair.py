"""Audit the two-capacitance family without relying on equality of its output alone."""
from copy import deepcopy
import unittest
from ..packet_family_study import settings


class ClosePairTests(unittest.TestCase):
    def setUp(self):
        self.ref=dict(initial=-.01,steps=1,training='0.08 0.09 3',
            settings='1 20 60 0 1 86000000 86000000 1.01 0.98')
        self.p=dict(baseline=20,edits=1,request=dict(middle_contacts=1,site=20,
            length=60,ticks=[20,200,245,520],middle_scale=1.01,distal_scale=.98,
            resistance=86000000,shared_resistance=86000000),
            stability=dict(low=.08,high=.09,limiter=3,initial_low=.1,initial_high=.09,proposals=1))

    def test_allowed_range(self):
        for gap in (40,45,60):
            self.p['request']['ticks'][2]=200+gap
            settings('D-capacity',self.p,self.ref)

    def test_reject_modified_fit(self):
        for field,index,value in [('resistance',5,85999999),('shared_resistance',6,86000001),
                                  ('middle_scale',7,1.021),('distal_scale',8,.959)]:
            p=deepcopy(self.p)
            p['request'][field]=value
            r=self.ref['settings'].split()
            r[index]=str(value)
            with self.assertRaises(ValueError):
                settings('D-capacity',p,dict(self.ref,settings=' '.join(r)))

    def test_geometry_and_budget(self):
        for change in (dict(ticks=[20,200,261,520]),dict(branch_counts=[]),dict(tip=0)):
            p=deepcopy(self.p)
            p['request'].update(change)
            with self.assertRaises(ValueError):
                settings('D-capacity',p,self.ref)
        with self.assertRaises(ValueError):
            settings('D-capacity',self.p,dict(self.ref,steps=2))
