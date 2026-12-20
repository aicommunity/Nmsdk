"""Protocol tests for D325 and A266. No NeuroModeler data required."""
from copy import deepcopy
import unittest
from ..packet_family_study import settings
from ..compare_c16r import changed, fixed_levels


class SelectiveTest(unittest.TestCase):
    def setUp(self):
        self.base=dict(baseline=4,edits=0,stability=dict(low=.1,high=.2,limiter=3,proposals=0))
        self.ref=dict(training='0.1 0.2 3')

    def test_isolated_offset_is_disclosed(self):
        d=dict(self.base,isolated_timing_ok=False,isolated_offset_ticks=-3,
               isolated_amplitude_error=.000001,fallback_step=5,
               request=dict(site=45,length=70,shared_resistance=50000000,resistance=40000000,
                            middle_scale=.995,distal_scale=1.003))
        ref=dict(self.ref,offset=-3,step=5,settings='1 45 70 0 2 40000000 50000000 .995 1.003')
        settings('D-gap',d,ref)
        for k,v in [('isolated_offset_ticks',-2),('isolated_timing_ok',True),
                    ('isolated_amplitude_error',1.e-4),('fallback_step',4),('baseline',2)]:
            with self.assertRaises(ValueError):
                settings('D-gap',dict(d,**{k:v}),ref)

    def test_stem_links_and_resistances(self):
        a=dict(self.base,request=dict(gain=2.1598832842500046,turn_on=.019279869369902336,
               synapse_ohms=[86000000]*4,unit_links=[543,460,210,40]))
        ref=dict(self.ref,settings='0 543 460 210 40'+' 86000000'*4)
        settings('A-sync',a,ref)
        for k,v in [('gain',2.2),('synapse_ohms',[86000001]*4),('unit_links',[543,461,210,40])]:
            b=deepcopy(a)
            b['request'][k]=v
            with self.assertRaises(ValueError):
                settings('A-sync',b,ref)
        with self.assertRaises(ValueError):
            settings('A-sync',dict(a,edits=1),ref)

    def test_observation_pairing_and_latency(self):
        old=[dict(ticks=[20,60+i,360,520],spikes=[632] if i<=1 else []) for i in range(33)]
        new=deepcopy(old)
        new[0]['spikes']=[]
        new[1]['spikes']=[631]
        new[2]['spikes']=[641]
        x=changed(old,new)
        self.assertEqual(x,dict(removed=[[20,60,360,520]],added=[[20,62,360,520]],
                                shifted=[[20,61,360,520]]))
        with self.assertRaisesRegex(ValueError,'different order'):
            changed(old,list(reversed(new)))

    def test_fixed_levels_require_one_link_contrast(self):
        x=dict(gain=2.,turn_on=.02,synapse_ohms=[86000000]*4,center=[20,71,190,520],
               unit_links=[541,471,330,40])
        a=dict(request=x,free_target=.13,free_negative=.14,threshold=.126)
        b=dict(request=dict(x,unit_links=[541,470,330,40]),free_target=.14,free_negative=.125,
               threshold=.129)
        self.assertTrue(fixed_levels(a,b)['new_foils_below_both'])
        b['free_negative']=.126
        self.assertFalse(fixed_levels(a,b)['new_foils_below_both'])
        b['request']['gain']=2.1
        with self.assertRaisesRegex(ValueError,'one-link'):
            fixed_levels(a,b)
