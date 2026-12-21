"""Cross-check saved stage choice before native test release."""
import unittest
from pathlib import Path
from unittest.mock import patch
from . import test_first
from .. import packet_family_study as family


class StagedTests(unittest.TestCase):
    def test_denies_axon(self):
        conf=dict(methods=['A-staged'],design='a',sealed='b')
        with patch.object(family,'sealed',return_value=(conf,None,None)), patch.object(family,'read',return_value=conf):
            with self.assertRaisesRegex(ValueError,'wrong staged method'):
                family.job(Path('.'),'A-staged','train')

    def test_first_separation_stops(self):
        first=test_first.FirstTests()
        first.setUp()
        p=dict(first.proposal,baseline=13,projection_steps=0)
        ref=dict(first.expect,steps=0,selected=9)
        family.settings('D-staged',p,ref)
        for override in [dict(projection_steps=1),dict(selected_baseline=0),dict(structural_edits=0)]:
            with self.assertRaises(ValueError):
                family.settings('D-staged',dict(p,**override),ref)

    def test_must_exhaust_projection(self):
        p=dict(baseline=13,stability=dict(low=.1,high=.11,limiter=3),
               selected_baseline=12,projection_steps=13,structural_edits=0,
               structural_trial=dict(low=.13,high=.12,limiter=1),
               request=dict(ticks=[20,80,214,520]))
        ref=dict(training='.1 .11 3',first=dict(edits=0,training='.13 .12 1'),steps=13,selected=12)
        with self.assertRaisesRegex(ValueError,'fallback'):
            family.settings('D-staged',p,ref)
        p['projection_steps']=ref['steps']=14
        p['request']['ticks']=[20,272,478,520]
        with self.assertRaisesRegex(ValueError,'fallback'):
            family.settings('D-staged',p,ref)
