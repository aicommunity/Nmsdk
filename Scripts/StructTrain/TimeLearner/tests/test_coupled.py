"""A295. Unit paths, a single edit and no hidden parameter change."""
import unittest
from copy import deepcopy
from ..packet_family_study import settings


class CoupledChecks(unittest.TestCase):
    def setUp(self):
        self.ref = dict(training='0.08 0.09 3', search='0.1 0.09 1 1',
                        settings='0 553 277 108 40 86000000 86000000 86000000 86000000')
        self.p = dict(baseline=8, edits=1, request=dict(unit_links=[553,277,108,40],
                      synapse_ohms=[86000000]*4, gain=2.1598832842500046, turn_on=.019279869369902336),
                      stability=dict(low=.08, high=.09, limiter=3, initial_low=.1,
                                     initial_high=.09, proposals=1))

    def test_fixed(self):
        settings('A-coupled', self.p, self.ref)
        for change in (dict(delays=[553,277,108,40]), dict(unit_links=[553,277,107,40]),
                       dict(gain=2.16), dict(turn_on=.02), dict(synapse_ohms=[85000000]*4)):
            p=deepcopy(self.p)
            p['request'].update(change)
            with self.assertRaises(ValueError):
                settings('A-coupled',p,self.ref)

    def test_budget(self):
        self.ref['search']='0.1 0.09 2 1'
        self.p['stability']['proposals']=2
        with self.assertRaises(ValueError):
            settings('A-coupled',self.p,self.ref)
