"""Protocol tests for C18 allocation, admission and open controls."""
import unittest
from .. import allocate_c18 as a
from ..compare_c18 import overlap
from ..estimate_c18_pause import estimate
from ..check_c18_controls import interval


class C18(unittest.TestCase):
    def test_schedule(self):
        p={m:dict(training='x') for m in a.METHODS}
        self.assertEqual(len(a.scheduled(p)),12)
        p['A-if']['collision']='0'
        self.assertEqual(a.scheduled(p),[m for m in a.METHODS if m!='A-if'])
        p['A-if']['settings']='changed'
        with self.assertRaisesRegex(ValueError,'equivalence'):a.scheduled(p)
        del p['D-tip']
        with self.assertRaisesRegex(ValueError,'missing'):a.scheduled(p)

    def test_disjoint_tangents(self):
        t='state 100 1 1.2 1.1\nstate 80 1.25 1.21 1.09\nintersection 1.21 1.09 0'
        self.assertEqual(interval(t)['point'],0)
        with self.assertRaises(ValueError):interval(t.replace('intersection 1.21','intersection 1.20'))
        with self.assertRaises(ValueError):interval(t+'\nstate 90 1.11 1 1.25')

    def test_pause(self):
        m=dict(threshold=.5,late_max=.51,early_max=.1,foil_max=.45,stability={'low':.42})
        b=dict(m,request=dict(length=10,middle_scale=1,distal_scale=1))
        x=dict(m,request=dict(unit_links=[100,80,60,40]))
        s=estimate(b,x)
        self.assertEqual(s['ticks'],20+147+s['tail'])
        self.assertLessEqual((1-1/28.8)**s['tail'],s['training_reserve'])
        self.assertGreater((1-1/28.8)**(s['tail']-1),s['training_reserve'])
        with self.assertRaises(ValueError):estimate(b,dict(x,late_max=.5))

    def test_start_tuple_collision(self):
        u=[27,101,411,527]
        v=[27,102,411,527]
        self.assertEqual(overlap([u,v,v],[v,v]),
                         dict(total=3,distinct=2,matches=1,matched_packets=2))
