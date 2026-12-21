"""Allocation and training-only choices for C28, with synthetic fixtures."""
import unittest
from .. import allocate_c28 as stage
from .. import common_temporal_allocation as allocation


class C28Tests(unittest.TestCase):
    def setUp(self):
        self.seed=bytes(range(32))
        self.old=[allocation.packet((20,160,240,520))]
        self.opts=dict(contrasts=True,reserve_controls=True,reserve_early=True,
                       reserve_middle=True,require_middle=True)

    def test_middle_requires_reservation(self):
        with self.assertRaisesRegex(ValueError,'middle pair must be reserved'):
            allocation.allocate(self.seed,self.old,require_middle=True)
        for key in ('reserve_middle','contrasts'):
            with self.assertRaises(ValueError):
                allocation.allocation_options(dict(self.opts,name='C28',**{key:False}))

    def test_pair_is_new_and_off_panel(self):
        opts=allocation.allocation_options(dict(self.opts,name='C28'))
        d,_,_=allocation.allocate(self.seed,self.old,**opts)
        pair,=allocation.middle_controls(d.target.ticks)
        self.assertNotIn(pair,self.old)
        self.assertNotIn(pair,d.test+d.calibration)
        allocation.check_contrasts(d)
        other,_,_=allocation.allocate(self.seed,self.old+[pair],**opts)
        self.assertNotEqual(d.target,other.target)
        self.assertNotIn(pair,allocation.middle_controls(other.target.ticks))
        self.assertFalse(allocation.allocation_options(dict(self.opts,name='C27',require_middle=False))['require_middle'])

    def test_stem_switch_only_on_collision(self):
        pred={m:{} for m in stage.PRIMARY}
        with self.assertRaisesRegex(ValueError,'missing prediction'):
            stage.selection(pred)
        for flag in (0,1):
            pred['A-route']=dict(prior_collision=flag)
            native,omitted=stage.selection(pred)
            self.assertEqual('A-route' in native,bool(flag))
            self.assertEqual('A-route' in omitted,not flag)
            self.assertEqual(native[:len(stage.PRIMARY)],list(stage.PRIMARY))
