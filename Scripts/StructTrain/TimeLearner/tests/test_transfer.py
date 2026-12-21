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
