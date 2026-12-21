"""Preserve training-only decisions on held-out assignments."""
import unittest
from .. import allocate_c32 as p


class PolicyFirstTests(unittest.TestCase):
    def setUp(self):
        self.trial=dict(training='.2 .1 4',edits=3)
        self.fixed=dict(first=self.trial,training='.3 .2 4',refused='training gap',
                        placement=[103,40,5,-2],selected=18)
        self.staged=dict(first=self.trial,selected=0,steps=6,training='.2 .21 3')

    def test_refine_once(self):
        d=p.decision(self.fixed,self.staged)
        self.assertEqual((d['policy_source'],d['failed'],d['first']['edits']),(13,18,6))
        self.assertEqual(d['initial'],self.trial)
        with self.assertRaises(ValueError):
            p.decision(self.fixed,dict(self.staged,selected=9))

    def test_no_retry_after_calibration_or_error(self):
        for reason in ('packet_calibration_gap','packet_displacement_case'):
            d=p.decision(dict(self.fixed,refused=reason),self.staged)
            self.assertEqual((d['policy_source'],d['refused']),(18,reason))

    def test_geometry_before_release(self):
        d=p.decision(dict(first=self.trial,refused='packet_fixed_geometry'),self.staged)
        self.assertEqual((d['policy_source'],d['failed']),(13,9))
        x=dict(self.trial,training='.1 .2 4')
        d=p.decision(dict(first=x,refused='packet_fixed_geometry'),self.staged)
        self.assertEqual(d['policy_source'],18)

    def test_only_eight_projects(self):
        for collision in (0,5):
            q={m:{} for m in p.PRIMARY}
            q['D-displaced'],q['D-staged']=self.fixed,self.staged
            q['D-policy']=p.decision(self.fixed,self.staged)
            q['A-route']=dict(prior_collision=collision)
            q['A-coupled']={}
            q['A-policy']=dict(prior_collision=5,policy_source=7) if collision else dict(policy_source=8)
            methods,refs=p.selection(q)
            self.assertEqual(len(methods),8)
            self.assertEqual(set(methods)|set(refs),set(q))
            with self.assertRaises(ValueError):
                p.selection(dict(q,**{'A-policy':{}}))
