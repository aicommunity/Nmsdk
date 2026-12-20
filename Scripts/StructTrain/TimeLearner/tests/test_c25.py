"""C25. The control schedule is fixed by training, never by calibration success."""
import unittest
from .. import allocate_c25 as a


class Schedule(unittest.TestCase):
    def make(self,gap):
        p={m:{} for m in a.PRIMARY+tuple(a.SECONDARY)}
        p['A-route']['collision']='0 27 89 401 529'
        p['D-restore']=dict(training='0.1 0.2 1')
        trial=dict(training=f'0 {gap} 3',rule=['0']*16)
        p['D-first']=a.choose(trial,p['D-restore'])
        return p

    def test_limit(self):
        for gap in (-1,0,8.e-10):
            p=self.make(gap)
            self.assertEqual(p['D-first']['stage'],8)
            self.assertEqual(a.selection(p)[0],list(a.PRIMARY))
            p['D-first']['training']='0 0 2'
            with self.assertRaises(ValueError):a.selection(p)

    def test_structural(self):
        p=self.make(8.1e-10)
        self.assertIn('D-restore',a.selection(p)[0])
        self.assertNotIn('A-joint',a.selection(p)[0])
        p['A-route']['collision']='3 27 89 401 529'
        p['A-joint']['accepted']='0.2'
        self.assertIn('A-joint',a.selection(p)[0])
        p['D-first']['stage']=8
        with self.assertRaises(ValueError):a.selection(p)

    def test_scale_retained(self):
        from unittest.mock import patch, Mock
        from pathlib import Path
        d=Mock()
        d.target.ticks=(20,125,225,520)
        base=dict(settings='1 45 100 0 2 86000000 86000000 1 1',
                  training='0.2 0.1 3',refused='training gap')
        with patch.object(a,'sealed',return_value=(None,d,None)), \
             patch.object(a.subprocess,'check_output') as run:
            for log,steps in [('singular',0),('outside',0),('guarded 1 540 -1e-5',1)]:
                run.return_value='nominal 45 100 0 -0.1\n'+log
                r=a.scale_reference(Path('.'),Path('.'),base)
                self.assertEqual((r['settings'],r['refused'],r['trials']),
                                 (base['settings'],'training gap',steps))
            run.return_value='nominal 43 100 0 -0.1\noutside'
            with self.assertRaises(ValueError):a.scale_reference(Path('.'),Path('.'),base)
