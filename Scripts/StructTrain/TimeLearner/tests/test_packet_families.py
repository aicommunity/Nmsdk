"""S25 protocol guards, exercise only synthetic data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from .. import packet_family_study as s
from ..common_temporal_allocation import seal, check_contrasts, middle_controls


class FamilyTest(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.methods=[m+'-'+a for m in 'DA' for a in ('S','RC','full')]
        seal(self.root/'sealed',bytes(range(32)),[s.packet((20,67,180,520))],
             dict(name='S25-N',reserve_controls=True,reserve_early=True))
        s.setup(self.root,'f'*64,self.methods)

    def test_six_training_requests_no_tests(self):
        _,d,_=s.sealed(self.root)
        check_contrasts(d)
        self.assertTrue(set(middle_controls(d.target.ticks)).isdisjoint(d.calibration+d.test))
        for m in self.methods:
            t=s.job(self.root,m,'train')
            self.assertEqual(t['method'],m[0])
            self.assertEqual(t['baseline'],{'S':1,'RC':2,'full':0}[m.split('-')[1]])
            self.assertTrue(t['train'] and t['robust'] and not t['inputs'] and not t['model'])
            self.assertEqual(t['target'],list(d.target.ticks))
            self.assertEqual(t['calibration'],[list(p.ticks) for p in d.calibration[1:]])
            with self.assertRaises(ValueError):
                s.job(self.root,m,'part0')

    def test_no_cross_family_release(self):
        commitment,d,_=s.sealed(self.root)
        proof=dict(protocol=commitment['design'],trained='a'*64,graph=s.digest(['a'*64,{}]))
        adm=dict(variant='A-S',proof=proof,sha=s.digest(proof),model='{}')
        for m in ('D-S','A-RC','A-full'):
            with self.assertRaises(ValueError):
                s.job(self.root,m,'part1',adm)
        with self.assertRaises(ValueError):
            s.job(self.root,'A-S','part1',dict(adm,model='{"a":1}'))
        blocks=[s.job(self.root,'A-S',x,adm) for x in s.PHASES]
        self.assertEqual([len(x['inputs']) for x in blocks],[11,11,11,1])
        self.assertEqual(sum([x['inputs'] for x in blocks[:-1]],[]),[list(p.ticks) for p in d.test])
        self.assertEqual(blocks[-1]['inputs'],[list(d.target.ticks)])

    def test_reject_wrong_previous(self):
        with self.assertRaisesRegex(ValueError,'requires C15'):
            s.allocate_new(self.root/'other',self.root,'f'*64,self.methods,{})
        self.assertFalse((self.root/'other').exists())

    def test_fixed_nominals(self):
        q=dict(stability=dict(high=.4,low=.2,limiter=3),baseline=1,
               request=dict(gain=2.1598832842500046,turn_on=.019279869369902336,
                            unit_links=[511,380,116,40],synapse_ohms=[86000000]*4))
        ref=dict(training="0.2 0.4 3",settings="0 511 380 116 40"+" 86000000"*4)
        s.settings('A-S',q,ref)
        q['request']['synapse_ohms'][1]=85999999
        with self.assertRaisesRegex(ValueError,'synapse tuning'):
            s.settings('A-S',q,ref)

    def test_fixed_dendrite(self):
        q=dict(stability=dict(high=.4,low=.2,limiter=3),baseline=1,
               request=dict(site=21,length=56,middle_contacts=1,resistance=86000000,
                            shared_resistance=86000000,middle_scale=1,distal_scale=1))
        ref=dict(training="0.2 0.4 3",settings="1 21 56 0 1 86000000 86000000 1 1")
        s.settings('D-S',q,ref)
        q['request']['middle_scale']=1.001
        with self.assertRaisesRegex(ValueError,'tuning'):
            s.settings('D-S',q,ref)
