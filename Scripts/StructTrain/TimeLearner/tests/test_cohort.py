"""First assignments and overlapping panels are different denominators."""
from copy import deepcopy
import unittest
from ..common_cohort import compare_pairs


def panel(*errors):
    return dict(admit=True,hit=True,onset=545,errors=dict(enumerate(errors)),cpu_us=123)


class FirstPairs(unittest.TestCase):
    def test_disjoint(self):
        a,b=panel(False),dict(admit=False)
        q=compare_pairs(dict(X=a,Y=b),dict(X=b,Y=a))
        self.assertIsNone(q['decisions'])
        self.assertEqual((q['left_only'],q['right_only']),(['X'],['Y']))

    def test_same_false(self):
        x={'X':panel(True,False)}
        q=compare_pairs(x,x)['decisions']
        self.assertEqual(q['negatives'],2)
        self.assertEqual(q['both_false'],1)
        self.assertEqual(q['left_false_only']+q['right_false_only'],0)

    def test_direction(self):
        x,y=dict(X=panel(False,True)),dict(X=dict(panel(True,True),onset=645))
        before=deepcopy((x,y))
        q=compare_pairs(x,y)['decisions']
        self.assertEqual((q['left_false_only'],q['right_false_only']),(0,1))
        self.assertEqual(q['latency_change_ms'],{'X':5.0})
        self.assertEqual(before,(x,y))

    def test_mismatch(self):
        with self.assertRaisesRegex(ValueError,'different assignments'):
            compare_pairs(dict(X=panel(True)),dict(Y=panel(False)))
        with self.assertRaisesRegex(ValueError,'different order'):
            compare_pairs(dict(X=panel(True)),dict(X=panel(False,True)))
