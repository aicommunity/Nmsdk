"""C19 protocol checks independent of new NeuroModeler projects."""
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
from .. import allocate_c19 as alloc
from .. import controls_c19 as controls
from .. import guard_c19 as guard


class C19(unittest.TestCase):
    def test_schedule(self):
        p={m:dict(training='x') for m in alloc.METHODS}
        p['A-if']['collision']='0'
        self.assertEqual(len(alloc.scheduled(p)),11)
        p['A-if']['training']='y'
        with self.assertRaisesRegex(ValueError,'equivalence'):alloc.scheduled(p)
        p['A-if']['collision']='1'
        self.assertEqual(alloc.scheduled(p),list(alloc.METHODS))

    def test_return_two_scales_only(self):
        t=[20,254,451,520]
        a=dict(train=True,inputs=[],target=t,calibration=[t]*16)
        r=dict(ticks=t,length=66,site=18,middle_contacts=1,resistance=50016334,
               shared_resistance=59775935,middle_scale=1.003,distal_scale=1.006)
        from json import dumps
        def read(x):
            if x.endswith('-train.json'):return a
            return dict(evidence=dict(request=r),model=dumps(dict(request=r)))
        with patch.object(controls,'read',side_effect=read),patch.object(
                controls,'source',side_effect=lambda b,c,p:p):
            rows=controls.inputs(Path('.'),'D')
            u,v=rows['D-RC'][0],rows['D-unit'][0]
            self.assertEqual(v[0],u[0][:-2]+[1,1])
            self.assertEqual(v[1:],u[1:])
            a['inputs']=[t]
            with self.assertRaisesRegex(ValueError,'training only'):controls.inputs(Path('.'),'D')

    def test_guard_excluded(self):
        t=(20,113,439,520)
        p,=guard.middle_controls(t)
        d=SimpleNamespace(target=SimpleNamespace(ticks=t),test=(p,),calibration=())
        with patch.object(guard,'sealed',return_value=(None,d,None)):
            with self.assertRaisesRegex(ValueError,'overlap'):guard.declare(Path('.'))
