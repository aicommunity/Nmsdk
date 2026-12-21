"""C31. Prespecify the common runs and the one conditional axonal method."""
import unittest
from .. import allocate_c31 as protocol
from ..fixed_layout import layout


class C31Tests(unittest.TestCase):
    def test_decisions_precede_scoring(self):
        for collision in [0,5]:
            p={m:{} for m in protocol.PRIMARY}
            p['A-route']=dict(prior_collision=collision)
            jobs,skips=protocol.selection(p)
            self.assertEqual(len(jobs),9+bool(collision))
            self.assertEqual(set(jobs)|set(skips),set(protocol.PRIMARY)|{'A-route'})
            self.assertIn('D-displaced',jobs)
            self.assertIn('D-staged',jobs)
            self.assertEqual('A-route' in jobs,bool(collision))

    def test_independent_coordinates(self):
        q=dict(length=83,site=50,resistance=344000000,tip_quarters=2,middle_quarters=-2)
        end,sites=layout(q)
        self.assertEqual(end,84)
        self.assertEqual(sorted(sites),[1]*4+[49]*2+[50]*2+[83]*2+[84]*2)
        with self.assertRaises(ValueError):layout(dict(q,tip_quarters=-132))
