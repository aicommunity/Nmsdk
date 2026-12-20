"""Audit one two-capacitance fit and reject any change in geometry or resistance."""
from copy import deepcopy
import unittest
from ..packet_family_study import settings


class ScaleTests(unittest.TestCase):
    def setUp(self):
        self.ref=dict(structural='0.1 0.09 4',training='0.08 0.09 3',
            settings='1 20 60 120 1 86000000 86000000 1.01 0.98')
        self.p=dict(baseline=11,edits=1,request=dict(middle_contacts=1,site=20,
            length=60,tip=120,middle_scale=1.01,distal_scale=.98,resistance=86000000),
            stability=dict(low=.08,high=.09,limiter=3,initial_low=.1,initial_high=.09,proposals=1))

    def test_scale(self):
        settings('D-scale',self.p,self.ref)

    def test_wrong_setting(self):
        for changed in [dict(middle_scale=.99),dict(distal_scale=1.01),dict(shared_resistance=86000000),
                        dict(resistance=85000000),dict(middle_contacts=2),dict(branch_counts=[4,3,1,4]),
                        dict(site=21),dict(length=61),dict(tip=119)]:
            p=deepcopy(self.p)
            p['request'].update(changed)
            with self.assertRaises(ValueError):settings('D-scale',p,self.ref)

    def test_outside(self):
        p=deepcopy(self.p)
        p['request']['distal_scale']=.95
        self.ref['settings']=self.ref['settings'].replace('0.98','0.95')
        with self.assertRaises(ValueError):settings('D-scale',p,self.ref)

    def test_not_single(self):
        self.p['stability']['proposals']=2
        with self.assertRaises(ValueError):settings('D-scale',self.p,self.ref)

    def test_shared(self):
        del self.p['request']['tip']
        del self.p['request']['middle_contacts']
        self.p['request']['shared_resistance']=86000000
        self.ref['settings']='1 20 60 0 2 86000000 86000000 1.01 0.98'
        settings('D-scale',self.p,self.ref)
        self.p['request']['shared_resistance']=85000000
        self.ref['settings']='1 20 60 0 2 86000000 85000000 1.01 0.98'
        with self.assertRaises(ValueError):settings('D-scale',self.p,self.ref)
