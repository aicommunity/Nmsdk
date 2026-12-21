import unittest
from unittest.mock import Mock
from ..policy430 import check_policy


class PolicyTests(unittest.TestCase):
    def test_select_stem(self):
        for collision,rule,goal in ((0,8,'A-coupled'),(5,7,'A-route')):
            mocked=Mock()
            x=dict(policy_source=rule,collision=collision,baseline=19)
            check_policy('A-policy',x,x,mocked)
            self.assertEqual(mocked.call_args.args[0],goal)
            with self.assertRaises(ValueError):
                check_policy('A-policy',dict(x,collision=not collision),x,mocked)

    def test_select_fixed(self):
        x=dict(policy_source=18,separated=True,baseline=19)
        mock=Mock()
        check_policy('D-policy',x,x,mock)
        self.assertEqual(mock.call_args.args[0],'D-displaced')
        for q in [dict(separated=False),dict(baseline=18),dict(policy_source=13)]:
            with self.assertRaises(ValueError):check_policy('D-policy',dict(x,**q),x,mock)

    def test_late_fallback(self):
        ref=dict(policy_source=13,initial=dict(training='.12 .11 1',edits=3),failed=14)
        x=dict(baseline=19,policy_source=13,separated=True,selected_baseline=0,first_edits=3,
               first_trial=dict(low=.12,high=.11,limiter=1),failed_rule=14)
        mock=Mock()
        check_policy('D-policy',x,ref,mock)
        self.assertEqual(mock.call_args.args[0],'D-staged')
        for q in [dict(failed_rule=9),dict(first_edits=4),dict(selected_baseline=9),
                  dict(first_trial=dict(low=.1,high=.11,limiter=1))]:
            with self.assertRaises(ValueError):check_policy('D-policy',dict(x,**q),ref,mock)
