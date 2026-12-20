"""Synthetic C20R protocol and regression guards. No research test inputs."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import unittest
from .. import packet_family_study as study
from .. import guard_c20 as guard
from ..predict_c20r import NEW, NODES


class Repeat(unittest.TestCase):
    def test_training_is_isolated(self):
        t=study.packet((20,70,260,520))
        d=SimpleNamespace(target=t,calibration=[t]*17)
        wrong=('A-pair','D-edges')
        cfg=dict(methods=NEW+wrong,design='a',sealed='z',binary='x')
        with patch.object(study,'sealed',return_value=(dict(design='a',sealed='z'),d,None)), \
                patch.object(study,'read',return_value=cfg):
            for m in wrong:
                with self.assertRaisesRegex(ValueError,'wrong C20R method'):
                    study.job(Path('.'),m,'train')
            for m in NEW:
                j=study.job(Path('.'),m,'train')
                self.assertEqual((j['baseline'],j['train'],j['inputs'],j['model']),(6,True,[],''))
                self.assertEqual(len(j['calibration']),16)
                with self.assertRaisesRegex(ValueError,'admission'):
                    study.job(Path('.'),m,'part1')

    def test_guard_routing(self):
        d=SimpleNamespace(target=study.packet((20,70,260,520)),test=[],calibration=[])
        probe,=guard.middle_controls(d.target.ticks)
        plan=dict(time=1,ticks=list(probe.ticks),nodes=NODES,diagnostic='p')
        for m in NEW:
            a=dict(released=2,model='frozen')
            z=dict(train=False,model=a['model'])
            with patch.object(guard,'read',side_effect=[a,plan,z]), \
                    patch.object(guard,'sealed',return_value=(None,d,None)), \
                    patch.object(guard,'sha',return_value='p'):
                task=guard.job(Path('.'),m,NODES)
            self.assertEqual(task['node'],NODES[m])
            self.assertEqual(task['inputs'],[plan['ticks']])
            self.assertFalse(task['train'])

    def test_does_not_hide_timing_failure(self):
        q=dict(stability=dict(high=.4,low=.2,limiter=3,initial_low=.2,initial_high=.4,proposals=0),
               baseline=6,edits=0,request=dict(site=21,length=56,middle_contacts=1,resistance=86000000,
                  shared_resistance=86000000,middle_scale=1,distal_scale=1),
               fallback_step=2,paired_contacts=True,isolated_offset_ticks=-14,
               isolated_timing_ok=False,isolated_amplitude_error=-.03)
        ref=dict(training="0.2 0.4 3",settings="1 21 56 0 1 86000000 86000000 1 1",
                 branch="2 1 -14 -.03",search=".2 .4 0 0")
        study.settings('D-pair',q,ref)
        q['isolated_timing_ok']=True
        with self.assertRaisesRegex(ValueError,'paired response'):
            study.settings('D-pair',q,ref)

    def test_stem_identity(self):
        q=dict(stability=dict(high=.4,low=.2,limiter=3,initial_low=.2,initial_high=.4,proposals=0),
               baseline=6,edits=0,request=dict(unit_links=[540,450,300,40],gain=2.2,turn_on=.02,
                   synapse_ohms=[86000000]*4),collision=5,nominal_starts=[27,117,267,527],
               collision_input=[20,109,259,520])
        ref=dict(training="0.2 0.4 3",settings="0 540 450 300 40"+" 86000000"*4,
                 stem="2.2 .02",collision="5 27 117 267 527 20 109 259 520",search=".2 .4 0 0")
        study.settings('A-edges',q,ref)
        q['request']['turn_on']=.021
        with self.assertRaisesRegex(ValueError,'joint stem'):
            study.settings('A-edges',q,ref)
