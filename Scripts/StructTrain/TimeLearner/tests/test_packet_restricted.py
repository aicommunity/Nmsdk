"""Protocol tests with synthetic stimuli for the restricted variants."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from .. import packet_family_study as s
from ..packet_stem_pairs import decode
from ..common_temporal_allocation import seal


class RestrictedTest(unittest.TestCase):
    def setUp(self):
        self.base=dict(baseline=3,edits=0,stability=dict(low=.1,high=.2,limiter=2,
                       initial_low=.1,initial_high=.2,proposals=0))
        self.ref=dict(training='0.1 0.2 2',search='0.1 0.2 0 0')

    def test_fixed_capacitance(self):
        d=dict(self.base,request=dict(site=21,length=57,middle_scale=1,distal_scale=1,
               resistance=47000000,shared_resistance=49000000,middle_contacts=1))
        ref=dict(self.ref,settings='1 21 57 0 1 47000000 49000000 1 1')
        s.settings('D-R',d,ref)
        for key,val in [('middle_scale',1.001),('distal_scale',1.0001),('site',20),
                        ('tip',59),('resistance',1),('shared_resistance',86000001)]:
            v=copy.deepcopy(d)
            v['request'][key]=val
            with self.assertRaises(ValueError):s.settings('D-R',v,ref)

    def nominal(self):
        d=dict(self.base,collision=0,collision_input=[],nominal_starts=[27,100,280,530],
               request=dict(gain=2.1598832842500046,turn_on=.019279869369902336,
               synapse_ohms=[86000000]*4,unit_links=[543,470,290,40]))
        ref=dict(self.ref,settings='0 543 470 290 40'+' 86000000'*4,
                 stem='2.1598832842500046 .019279869369902336',collision='0')
        for i in range(8):
            ref['row'+str(i)]=f'20 {93+i} 270 520 27 {100+i} 280 530 51 115 304 553 27 {100+i} 280 530'
        return d,ref

    def test_nominal_no_tuning(self):
        d,r=self.nominal()
        s.settings('A-if',d,r)
        d['request']['gain']=2.23
        r['stem']='2.23 .019279869369902336'
        with self.assertRaisesRegex(ValueError,'unnecessary'):s.settings('A-if',d,r)

    def test_identical_starts(self):
        d,r=self.nominal()
        r['row4']=r['row4'].replace('27 104','27 100',1)
        with self.assertRaisesRegex(ValueError,'onset'):s.settings('A-if',d,r)
        r['collision']='4'
        d.update(collision=4,collision_input=[20,97,270,520])
        s.settings('A-if',d,r)
        r['row4']=r['row4'].replace('27 104','27 100')
        with self.assertRaisesRegex(ValueError,'unresolved'):s.settings('A-if',d,r)

    def test_width_and_level(self):
        signal=[(t+i,v) for t in (26,94,336,528) for i,v in ((0,1),(20,0))]
        signal=list(map(list,signal))
        self.assertEqual(decode(signal),[26,94,336,528])
        self.assertEqual(decode([signal[0],[55,0],*signal[2:]]),[26,94,336,528])
        for bad in ([25,0],[46,1],[94,0]):
            with self.assertRaises(ValueError):decode([signal[0],bad,*signal[2:]])
        with self.assertRaises(ValueError):decode(signal[:6])

    def test_scope_and_empty_input(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            seal(root/'sealed',bytes(range(32)),[s.packet((20,67,180,520))],
                 dict(name='S25-N',reserve_controls=True,reserve_early=True))
            s.setup(root,'f'*64,['A-if','D-R'])
            for m in ['D-R','A-if']:
                task=s.job(root,m,'train')
                self.assertEqual(task['baseline'],3)
                self.assertTrue(task['train'] and not task['model'] and not task['inputs'])
                with self.assertRaises(ValueError):s.job(root,m,'part0')
