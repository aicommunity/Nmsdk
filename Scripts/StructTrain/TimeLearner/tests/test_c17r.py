"""Protocol tests for C17R controls and fixed model identity."""
import unittest
from unittest.mock import patch
from .. import packet_family_study as study
from .. import history_c17r as h
from ..packet_project_reader import ROW
from .. import build_c17r_history as build
from pathlib import Path
from types import SimpleNamespace


class TestFollowup(unittest.TestCase):
    def test_new_mode_is_method_specific(self):
        target=SimpleNamespace(ticks=(20,71,422,520))
        d=SimpleNamespace(target=target,calibration=[target]*17)
        wrong=('A-tip','D-joint')
        right=('D-tip','A-joint')
        with patch.object(study,'sealed',return_value=(dict(design='a',sealed='z'),d,None)), \
                patch.object(study,'read',return_value=dict(methods=right+wrong,design='a',sealed='z',binary='x')):
            for m in wrong:
                with self.assertRaisesRegex(ValueError,'wrong C17R method'):
                    study.job(Path('.'),m,'train')
            for m in right:
                j=study.job(Path('.'),m,'train')
                self.assertEqual((j['baseline'],j['inputs'],j['model'],j['train']),(5,[],'',True))

    def test_one_step_nominal(self):
        q=dict(low=.11,high=.12,limiter=3,initial_low=.12,initial_high=.11,proposals=1)
        r=dict(gain=2.1598832842500046,turn_on=.019279869369902336,
               synapse_ohms=[86000000]*4,unit_links=[545,477,142,40])
        ref=dict(training='.11 .12 3',search='.12 .11 1 1',
                 settings='0 545 477 142 40 86000000 86000000 86000000 86000000')
        p=dict(request=r,baseline=5,stability=q,edits=1)
        study.settings('A-joint',p,ref)
        with self.assertRaisesRegex(ValueError,'stem parameter'):
            study.settings('A-joint',dict(p,request=dict(r,gain=2)),ref)
        with self.assertRaisesRegex(ValueError,'synapse'):
            study.settings('A-joint',dict(p,request=dict(r,synapse_ohms=[1]*4)),ref)
        with self.assertRaisesRegex(ValueError,'one correction'):
            study.settings('A-joint',dict(p,stability=dict(q,proposals=2)),ref)

    def test_prior_is_recorded(self):
        data=b''.join(ROW.pack(i/20000,int(20<=i<40),float(i in (40,41,43)),0.,.1)
                      for i in range(h.COUNT))
        self.assertEqual(h.check_trace(data,[20],.1),[40,43])
        for ticks,threshold in (([],.1),([21],.1),([20],.11)):
            with self.assertRaisesRegex(ValueError,'stimulus or level'):
                h.check_trace(data,ticks,threshold)
        with self.assertRaisesRegex(ValueError,'short history trace'):
            h.check_trace(data[:-1],[20],.1)

    def test_controller_guard(self):
        with self.assertRaisesRegex(ValueError,'version'):
            build.instrument('unknown source version')

    def test_two_separable_pairs_can_be_incompatible(self):
        from ..compare_c17r import threshold_bounds
        t=[20,71,422,520]
        f=[20,72,422,520]
        rows=[dict(ticks=p,preceding=before,free_peak=v) for p,before,v in
              [(t,False,.21),(f,False,.20),(t,True,.31),(f,True,.30)]]
        bounds=threshold_bounds(rows,t)
        self.assertGreater(bounds['reset']['gap'],0)
        self.assertGreater(bounds['prior']['gap'],0)
        self.assertAlmostEqual(bounds['together']['gap'],-.09)
        with self.assertRaisesRegex(ValueError,'history contrast'):
            threshold_bounds(rows[:-1],t)
