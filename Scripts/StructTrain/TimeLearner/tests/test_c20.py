"""Controls for the C20 refusal audit. No independent examples needed."""
import unittest
from .. import allocate_c20 as alloc
from ..controls_c20 import parse_d, assess, FIRST
from ..common_temporal_allocation import training_controls, middle_controls


class C20(unittest.TestCase):
    def test_no_alias_on_collision(self):
        p={m:dict(training='x') for m in alloc.METHODS}
        p['A-if']=dict(refused='unresolved onset collision')
        self.assertEqual(alloc.scheduled(p),list(alloc.METHODS))

    def test_two_different_training_neighbours(self):
        t=(20,73,185,520)
        a=training_controls(t)
        self.assertEqual(a[4].ticks,(20,72,184,520))
        self.assertEqual(a[3].ticks,(20,73,184,520))
        self.assertNotIn(middle_controls(t)[0],a)

    def test_d330_interval(self):
        data=''.join(f'{i} 0.125\n' for i in [*range(9),11,*range(12,29)])
        data+='train 0.5 0.25 3 0.25\nwith_calibration 0.5 0.25 3 0.25 1'
        self.assertEqual(parse_d(data)['combined_gap'],.25)
        with self.assertRaises(ValueError):parse_d(data.replace('13 0.125','13 0.625'))
        with self.assertRaises(ValueError):parse_d(data.replace('28 0.125\n',''))

    def test_distinct_first_admissions(self):
        records={t:dict(target=[i],methods={'A-S':dict(admitted=True,collisions=[])}) for i,t in enumerate(FIRST)}
        records['prior']=dict(target=[80],methods={'A-S':dict(admitted=True,collisions=[])})
        self.assertEqual(assess(records,[]),list(FIRST))
        records['prior']['target']=[0]
        with self.assertRaises(ValueError):assess(records,[])
