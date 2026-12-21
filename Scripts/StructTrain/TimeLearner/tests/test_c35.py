"""C35 shares C32 methods without borrowing its task or source revision."""
import unittest
from .. import allocate_c35 as p
from .. import allocate_c32, allocate_c34


class TransferTests(unittest.TestCase):
    def test_fixed_rules(self):
        self.assertEqual(p.PRIMARY, allocate_c32.PRIMARY)
        self.assertEqual(len(set(p.PRIMARY)), 8)
        self.assertIs(p.forecast, allocate_c32.forecast)
        self.assertIs(p.selection, allocate_c32.selection)
        self.assertEqual(p.NODES, allocate_c32.NODES)
        self.assertEqual(p.RULES, allocate_c32.RULES)

    def test_parent(self):
        self.assertEqual(p.BINARY, allocate_c34.BINARY)
        self.assertNotEqual(p.PARENT, allocate_c34.PARENT)
        self.assertNotEqual(p.PRIOR_TEST, allocate_c34.PRIOR_TEST)
