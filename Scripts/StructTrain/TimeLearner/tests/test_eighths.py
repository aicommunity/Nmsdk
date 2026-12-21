"""Audit one fixed 24-synapse arrangement and refuse a silent parameter change."""
import unittest
from copy import deepcopy
from ..packet_family_study import settings


class EighthTests(unittest.TestCase):
    def setUp(self):
        self.ref=dict(initial=-.01,steps=2,training='0.08 0.09 3',
                      estimates=[4.1,1.3],placement=[95,71,4,1])
        self.p=dict(baseline=21,edits=5,request=dict(site=71,length=95,
            ticks=[20,153,209,520],resistance=688000000,tip_eighths=4,middle_eighths=1,
            threshold=.085),tip_estimate=4.1,middle_estimate=1.3,
            stability=dict(low=.08,high=.09,limiter=3,initial_low=.1,initial_high=.09,proposals=2))

    def test_fixed(self):
        settings('D-eighths',self.p,self.ref)

    def test_reject(self):
        for changed in [dict(tip_eighths=3),dict(middle_eighths=0),dict(middle_scale=1),
                        dict(resistance=687999999),dict(ticks=[20,145,209,520])]:
            q=deepcopy(self.p)
            q['request'].update(changed)
            with self.assertRaises(ValueError):settings('D-eighths',q,self.ref)
        with self.assertRaises(ValueError):
            settings('D-eighths',dict(self.p,edits=6),self.ref)
