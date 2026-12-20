"""The selector must not replace a successful first fit or mix the two branches."""
from copy import deepcopy
import unittest
from ..packet_family_study import settings


class FirstTests(unittest.TestCase):
    def setUp(self):
        ref=dict(training='0.08 0.09 3',edits=1)
        self.expect=dict(position='25 60 -1 0',original='0.1 0.09 4',training=ref['training'],first=ref)
        q=dict(low=.08,high=.09,limiter=3,initial_low=.1,initial_high=.09,proposals=1)
        self.proposal=dict(baseline=10,edits=1,selected_baseline=9,structural_edits=1,
            request=dict(branch_counts=[4,3,1,4],site=24,length=25,tip=60,
                         middle_scale=1,distal_scale=1,resistance=344000000),
            stability=q,structural_trial=q.copy())

    def test_save_first(self):
        settings('D-first',self.proposal,self.expect)

    def test_switch_after_success(self):
        for changed in [dict(selected_baseline=8),dict(structural_edits=0),dict(edits=2)]:
            p=dict(self.proposal,**changed)
            with self.assertRaises(ValueError):settings('D-first',p,self.expect)

    def test_wrong_trial(self):
        for change in [dict(low=.1),dict(high=.1),dict(limiter=2),dict(proposals=2)]:
            p=deepcopy(self.proposal)
            p['structural_trial'].update(change)
            with self.assertRaises(ValueError):settings('D-first',p,self.expect)

    def test_parameter_fit(self):
        ref=dict(first=dict(training='0.11 0.10 2',edits=0),
                 settings='1 20 60 0 2 86000000 86000000 1 1',
                 training='0.08 0.09 3',search='0.09 0.08 1 1',branch='0 0 1 0')
        p=dict(self.proposal,selected_baseline=8,structural_edits=0,
               structural_trial=dict(low=.11,high=.10,limiter=2),fallback_step=0,
               paired_contacts=False,isolated_offset_ticks=1,isolated_timing_ok=True,
               isolated_amplitude_error=0,stability=dict(self.proposal['stability'],
               initial_low=.09,initial_high=.08),request=dict(site=20,length=60,
               resistance=86000000,middle_scale=1,distal_scale=1))
        settings('D-first',p,ref)
        with self.assertRaises(ValueError):settings('D-first',dict(p,selected_baseline=9),ref)
        p['request']['branch_counts']=[4,3,1,4]
        with self.assertRaises(ValueError):settings('D-first',p,ref)
