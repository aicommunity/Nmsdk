import unittest

from ..threshold_tolerance import limits,compare


class ToleranceTests(unittest.TestCase):
    def test_target_or_negative(self):
        self.assertAlmostEqual(limits(1.02,.1,.97,1.)['symmetric'],20000)
        self.assertAlmostEqual(limits(1.02,.1,.99,1.)['symmetric'],10000)

    def test_early_bound(self):
        self.assertAlmostEqual(limits(1.02,.995,.99,1.)['fall'],5000)
        with self.assertRaises(ValueError):limits(1.02,1.,.99,1.)

    def test_error_preserved(self):
        self.assertLess(limits(1.02,.1,1.01,1.)['symmetric'],0)

    def test_matched_only(self):
        a=dict(limits(1.02,.1,.97,1.),errors=0)
        b=dict(limits(1.03,.1,1.01,1.),errors=1)
        result=compare({'one':{'x':a,'y':b},'two':{'x':a},'three':{'x':a,'y':{'error':'refused'}}},'x','y')
        self.assertEqual(result['joint'],['one'])
        self.assertEqual(result['errors'],['one'])
        self.assertEqual(result['rise']['gain'],1)
        self.assertEqual(result['fall']['loss'],1)
