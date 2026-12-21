"""Audit fixed-nominal representation, dispatch and transfer evidence."""
from pathlib import Path
import unittest
from unittest.mock import patch
from .. import packet_family_study as family


class FixedTests(unittest.TestCase):
    def setUp(self):
        self.q=dict(low=.11,high=.12,limiter=1,proposals=0)
        self.r=dict(ticks=[20,296,466,520],site=15,length=56,middle_scale=1,distal_scale=1,
                    resistance=344000000,branch_counts=[0,4,4,4],threshold=.115)
        self.p=dict(stability=self.q,baseline=17,selected_baseline=9,structural_trial=self.q,
                    structural_edits=1,edits=1,request=self.r)
        self.ref=dict(first=dict(training='.11 .12 1',edits=1),selected=9,training='.11 .12 1',
                      unsplit=[15,56],trials=0)

    def test_fixed_nominal(self):
        family.settings('D-fixed',self.p,self.ref)
        for override in [dict(resistance=86000000),dict(middle_scale=.99),dict(distal_scale=1.01),
                         dict(branch_counts=[0,4,3,4]),dict(site=16),dict(length=55),
                         dict(tip=57),dict(shared_resistance=344000000)]:
            with self.assertRaises(ValueError):
                family.settings('D-fixed',dict(self.p,request=dict(self.r,**override)),self.ref)

    def test_selection(self):
        for override in [dict(selected_baseline=14),dict(baseline=9),dict(structural_edits=2),
                         dict(structural_trial=dict(self.q,limiter=2))]:
            with self.assertRaises(ValueError):
                family.settings('D-fixed',dict(self.p,**override),self.ref)

    def test_transfer_requires_failed_joint_pair(self):
        q=dict(low=.121,high=.12,limiter=5)
        r=dict(ticks=[20,121,359,520],site=40,length=99,direction=1,moved=2,
               resistance=344000000,threshold=.115)
        p=dict(self.p,selected_baseline=14,structural_trial=q,original_edits=1,edits=3,request=r,
               transfer_min=.16,transfer_max=1.17,stability=dict(self.q,proposals=2))
        ref=dict(self.ref,first=dict(training='.121 .12 5',edits=1),layout=[40,99,1,2],selected=14)
        family.settings('D-fixed',p,ref)
        for low,index in [(.11,5),(.121,1)]:
            with self.assertRaises(ValueError):
                family.settings('D-fixed',dict(p,structural_trial=dict(q,low=low,limiter=index)),
                                dict(ref,first=dict(training=f'{low} .12 {index}',edits=1)))

    def test_reject_axon(self):
        cfg=dict(methods=['A-fixed'],design='a',sealed='b')
        with patch.object(family,'sealed',return_value=(cfg,None,None)), patch.object(family,'read',return_value=cfg):
            with self.assertRaisesRegex(ValueError,'wrong D421 method'):
                family.job(Path('.'),'A-fixed','train')
