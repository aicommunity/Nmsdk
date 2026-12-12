"""Synthetic gate tests only; actual exclusions require the signed-source readback."""
import copy
import unittest
from close_excluded_tests import reconcile_exclusions, job, CHANNELS, TOLERANCES


class Exclusions(unittest.TestCase):
    def setUp(self):
        rows = {'historic':dict(stage='history',counted=None,upper_bound=8)}
        tests = []
        for top in CHANNELS:
            for v in TOLERANCES:
                tests.append(job('test',top,v))
                for phase in ('train','cal'):
                    key=f'short20k-{phase}-{top}-{v.lower()}'
                    rows[key]=dict(stage='Cal' if phase=='cal' else 'Train',counted=17,upper_bound=17,
                                   status='closed',threshold_accepted=False)
            for label in ('f','selected_f1_or_f5'):
                rows[f'short20k-test-{top}-{label}']=dict(stage='Test',limit=266,counted=None,upper_bound=266)
        self.decision=dict(scope='queue admission and exclusions only',latest_source_M40_closure_unix=11,
                           lock_unix=12,choices=[dict(topology=t,variant=None) for t in CHANNELS],
                           admissions=[],skipped=tests,lock_sha256='example')
        self.ledger=dict(cases=rows,totals=dict(Test=dict(pending_reserve=1064,counted=0,technical_reserve=0),
                      all=dict(pending_reserve=1064,counted=204,technical_reserve=8,maximum=5146)))

    def test_complete(self):
        closed=reconcile_exclusions(self.ledger,self.decision)
        self.assertEqual(closed['totals']['all']['upper_bound'],212)
        self.assertEqual(closed['totals']['Test']['upper_bound'],0)

    def test_incomplete(self):
        for edit in (dict(admissions=['started']),dict(lock_unix=10),dict(skipped=self.decision['skipped'][:-1])):
            with self.assertRaises(ValueError):
                reconcile_exclusions(copy.deepcopy(self.ledger),dict(self.decision,**edit))

    def test_successful_cal(self):
        self.ledger['cases']['short20k-cal-branch-f1']['threshold_accepted']=True
        with self.assertRaises(ValueError):
            reconcile_exclusions(self.ledger,self.decision)


if __name__=='__main__':
    unittest.main()
