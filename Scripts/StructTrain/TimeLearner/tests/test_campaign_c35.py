"""Regression checks on the two disjoint cohorts in the C35 synthesis."""
import unittest
from .. import first_attempts, paired_cohort, policy_observations, allocate_c35


class CohortTests(unittest.TestCase):
    def test_unrestricted(self):
        names = first_attempts.NAMES
        self.assertEqual(len(names), 18)
        self.assertEqual(names[:-1], tuple(paired_cohort.TASKS))
        self.assertEqual(names[-1], 'C35')
        self.assertTrue({'C28','C33','C34','C33R','C19R'}.isdisjoint(names))

    def test_baselines(self):
        self.assertEqual(set(first_attempts.BASE)|{'D-policy','A-policy'},set(allocate_c35.PRIMARY))
        self.assertEqual(policy_observations.study.__defaults__, (('C32','C33','C34'),))

    def test_refusal_excluded(self):
        hit = dict(fp=0, decisions=[1]+[0]*32, tick=545, threshold=.1, rise=2.,fall=4.,symmetric=2.)
        other = dict(hit, fp=1, decisions=[1,1]+[0]*31, tick=632)
        data = {'both':{'a':hit,'b':other},'left':{'a':hit,'b':None},
                'right':{'a':None,'b':hit},'neither':{'a':None,'b':None}}
        pair = paired_cohort.paired(data,'a','b')
        self.assertEqual(pair['common_negatives'],32)
        self.assertEqual(pair['differences'],{'both':[1]})
        self.assertEqual(pair['margins']['tick']['median'],87)
        self.assertEqual(pair['extra'],['right'])
        self.assertEqual(pair['lost'],['left'])
