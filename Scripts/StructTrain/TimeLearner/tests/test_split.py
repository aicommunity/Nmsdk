"""Structural transfer. Validate both signs, both sites and fixed nominal settings."""
from copy import deepcopy
import unittest
from ..packet_family_study import settings


class SplitTests(unittest.TestCase):
    def setUp(self):
        self.ref=dict(position='25 60 -1 0',original='0.1 0.09 4',training='0.08 0.09 3')
        self.p=dict(baseline=9,edits=1,request=dict(branch_counts=[4,3,1,4],
            site=24,length=25,tip=60,middle_scale=1,distal_scale=1,resistance=344000000),
            stability=dict(low=.08,high=.09,limiter=3,initial_low=.1,initial_high=.09,proposals=1))

    def test_attachment(self):
        for dm,dl,site,length,tip,sizes in [
                (-1,0,24,25,60,[4,3,1,4]), (1,0,25,26,60,[4,1,3,4]),
                (0,-1,25,59,60,[3,1,4,4]), (0,1,25,60,61,[1,3,4,4])]:
            self.ref.update(position=f'25 60 {dm} {dl}')
            self.p['request'].update(site=site,length=length,tip=tip,branch_counts=sizes)
            settings('D-split',self.p,self.ref)

    def test_changed_request(self):
        for changed in [dict(middle_scale=.99),dict(distal_scale=1.01),
                        dict(resistance=86000000),dict(middle_contacts=1),
                        dict(shared_resistance=344000000),dict(site=26),dict(tip=59),
                        dict(branch_counts=[4,1,3,4]),dict(branch_counts=[4,2,2,4])]:
            p=deepcopy(self.p)
            p['request'].update(changed)
            with self.assertRaises(ValueError):settings('D-split',p,self.ref)

    def test_double_transfer(self):
        self.ref.update(position='25 60 1 1')
        with self.assertRaises(ValueError):settings('D-split',self.p,self.ref)

    def test_excess_search(self):
        self.p['stability']['proposals']=2
        with self.assertRaises(ValueError):settings('D-split',self.p,self.ref)
