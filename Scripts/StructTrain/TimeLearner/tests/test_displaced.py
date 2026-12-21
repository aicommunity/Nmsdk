import unittest
from unittest.mock import patch
from pathlib import Path
from .. import packet_family_study as family
from ..compare_displaced import group, arrangement


class DisplacementTests(unittest.TestCase):
    def setUp(self):
        self.r=dict(ticks=[20,188,322,520],length=83,site=50,resistance=344000000,
                    threshold=.115,tip_quarters=2,middle_quarters=-2)
        self.p=dict(stability=dict(low=.11,high=.12,limiter=1,proposals=2),
                    structural_trial=dict(low=.121,high=.120,limiter=4,proposals=1),
                    original_edits=1,structural_edits=1,edits=4,selected_baseline=18,
                    baseline=18,request=self.r,tip_estimate=1.51,middle_estimate=-2.13)
        self.ref=dict(first=dict(training='.121 .12 4',edits=1),selected=18,training='.11 .12 1',
                      estimates=[1.51,-2.13],placement=[83,50,2,-2])

    def test_assignment(self):
        family.settings('D-displaced',self.p,self.ref)
        for override in [dict(tip_estimate=1.49),dict(baseline=17),dict(edits=3),dict(original_edits=2),
                         dict(structural_trial=dict(self.p['structural_trial'],proposals=0))]:
            with self.assertRaises(ValueError):
                family.settings('D-displaced',dict(self.p,**override),self.ref)

    def test_reject_parameter_or_position_change(self):
        for override in [dict(resistance=86000000),dict(distal_scale=1.001),dict(tip_quarters=1),
                         dict(middle_quarters=2),dict(site=49),dict(length=82)]:
            with self.assertRaises(ValueError):
                family.settings('D-displaced',dict(self.p,request=dict(self.r,**override)),self.ref)

    def test_contact_positions(self):
        self.assertEqual(group(15,-1),[14,15,15,15])
        self.assertEqual(group(15,-19),[10,10,10,11])
        self.assertEqual(group(15,-12),[12]*4)
        self.assertEqual(group(15,0),[15]*4)
        self.assertEqual(group(15,7),[16,17,17,17])
        self.assertEqual(arrangement(self.r),(84,[1]*4+[49]*2+[50]*2+[83]*2+[84]*2))

    def test_bounds_and_order(self):
        for override in [dict(middle_quarters=-196),dict(middle_quarters=132),
                         dict(tip_quarters=1720),dict(length=512)]:
            with self.assertRaises(ValueError):arrangement(dict(self.r,**override))

    def test_reject_axon(self):
        cfg=dict(methods=['A-displaced'],design='a',sealed='b')
        with patch.object(family,'sealed',return_value=(cfg,None,None)), patch.object(family,'read',return_value=cfg):
            with self.assertRaisesRegex(ValueError,'wrong D424 method'):
                family.job(Path('.'),'A-displaced','train')
