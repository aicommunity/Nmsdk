import unittest
from ..input_equivalence import collisions


class InputEquivalenceTests(unittest.TestCase):
    def test_presentations_are_not_distinct_signals(self):
        r=collisions([0,2,2,4,5,5],[2,3],[4],0)
        self.assertEqual(r,dict(against_target=1,against_train=2,against_cal=1,
                               distinct=4,new=1,repeated_within=2,new_presentations=2))

    def test_single_new_input(self):
        r=collisions([(1,2)],[(1,3)],[],(3,4))
        self.assertEqual(r['distinct'],1)
        self.assertEqual(r['new'],1)
