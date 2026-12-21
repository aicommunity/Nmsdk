"""D400. Never accept a guessed integer, a hidden RC trim or a change of family."""
from pathlib import Path
import unittest
from unittest.mock import patch
from .. import packet_family_study as family


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.p=dict(stability=dict(low=.11,high=.12,limiter=1,proposals=2),
                    baseline=14,edits=3,transfer_min=.16,transfer_max=1.17,
                    request=dict(ticks=[20,121,359,520],site=40,length=99,direction=1,
                                 moved=2,resistance=344000000,threshold=.115))
        self.expected=dict(training='.11 .12 1',layout=[40,99,1,2])

    def test_domain(self):
        family.settings('D-transfer',self.p,self.expected)
        for override in [dict(transfer_max=1),dict(transfer_max=2.1),dict(transfer_min=-.01),
                         dict(transfer_min=1),dict(baseline=9),dict(edits=1)]:
            with self.assertRaises(ValueError):
                family.settings('D-transfer',dict(self.p,**override),self.expected)

    def test_no_rc_adjustment(self):
        for key,value in [('resistance',86000000),('distal_scale',1.001),('moved',3),
                          ('direction',-1),('site',41),('length',100)]:
            r=dict(self.p['request'])
            r[key]=value
            with self.assertRaises(ValueError):
                family.settings('D-transfer',dict(self.p,request=r),self.expected)

    def test_no_axon(self):
        cfg=dict(methods=['A-transfer'],design='a',sealed='b')
        with patch.object(family,'sealed',return_value=(cfg,None,None)), patch.object(family,'read',return_value=cfg):
            with self.assertRaisesRegex(ValueError,'wrong D400 method'):
                family.job(Path('.'),'A-transfer','train')

    def test_half_step(self):
        r=dict(self.p['request'],site=25,length=113,direction=-1,resistance=688000000,
               moved=7,ticks=[20,71,422,520])
        p=dict(self.p,baseline=15,edits=9,request=r,transfer_min=2.26,transfer_max=3.51,
               stability=dict(self.p['stability'],proposals=3))
        ref=dict(self.expected,layout=[25,113,-1,7])
        family.settings('D-half',p,ref)
        for override in [dict(transfer_max=2.9),dict(transfer_min=1.99),dict(baseline=14),
                         dict(request=dict(r,resistance=344000000)),dict(edits=7)]:
            with self.assertRaises(ValueError):
                family.settings('D-half',dict(p,**override),ref)

    def test_translate(self):
        r=dict(self.p['request'],site=60,length=108,direction=-1,resistance=344000000,
               moved=1,middle_moved=2,ticks=[20,88,281,520])
        p=dict(self.p,baseline=16,edits=6,request=r,transfer_min=.408,transfer_max=1.393,
               initial_length=111,tip_steps=15,corrected=True,tip_estimate=15.46,middle_estimate=1.853,
               stability=dict(self.p['stability'],proposals=3))
        ref=dict(self.expected,layout=[60,108,-1,1,2],translation=[111,15,True])
        family.settings('D-translate',p,ref)
        for override in [dict(transfer_max=2.1),dict(transfer_min=1.),dict(baseline=15),
                         dict(request=dict(r,resistance=688000000)),dict(edits=5),
                         dict(initial_length=110),dict(tip_steps=14),dict(tip_estimate=15.51),
                         dict(corrected=False),dict(request=dict(r,middle_moved=1))]:
            with self.assertRaises(ValueError):
                family.settings('D-translate',dict(p,**override),ref)
