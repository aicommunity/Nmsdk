"""C30. Prespecify the common runs and the one conditional axonal method."""
import unittest
from .. import allocate_c30 as protocol
from ..fixed_layout import layout


class C30Tests(unittest.TestCase):
    def test_decisions_precede_scoring(self):
        for collision in [0,5]:
            p={m:{} for m in protocol.PRIMARY}
            p['A-route']=dict(prior_collision=collision)
            jobs,skips=protocol.selection(p)
            self.assertEqual(len(jobs),9+bool(collision))
            self.assertEqual(set(jobs)|set(skips),set(protocol.PRIMARY)|{'A-route'})
            self.assertIn('D-fixed',jobs)
            self.assertIn('D-staged',jobs)
            self.assertEqual('A-route' in jobs,bool(collision))

    def test_layout(self):
        q=dict(resistance=344000000,site=60,length=108,direction=-1,moved=1,middle_moved=2)
        end,sites=layout(q)
        self.assertEqual(end,108)
        self.assertEqual(sites,[1]*4+[60]*2+[59]*2+[108]*3+[107])
        with self.assertRaises(ValueError):layout(dict(q,moved=5))
        with self.assertRaises(ValueError):layout(dict(q,resistance=688000000))

    def test_distinct_attachments(self):
        for counts,tip,sites in [([0,4,4,4],{},3),([3,1,4,4],dict(tip=57),4)]:
            q=dict(site=15,length=56,middle_scale=1,distal_scale=1,branch_counts=counts,
                   resistance=344000000,**tip)
            end,locations=layout(q)
            self.assertEqual(len(locations),12)
            self.assertEqual(len(set(locations)),sites)
            self.assertEqual(max(locations),end)

    def test_independent_first_step(self):
        x=dict(training='1 2 3',edits=1)
        self.assertTrue(protocol.same_trial(x,dict(x,training='1.0 2.0 3')))
        self.assertFalse(protocol.same_trial(x,dict(x,training='1.0 2.0 4')))
        self.assertFalse(protocol.same_trial(x,dict(x,edits=0)))
