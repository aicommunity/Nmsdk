"""The nominal C29 rule must also accept targets without an auxiliary pair."""
import unittest
from .. import allocate_c28, allocate_c29
from .. import common_temporal_allocation as allocation


class C29Tests(unittest.TestCase):
    def test_return_to_c13(self):
        opts=dict(contrasts=True,reserve_controls=True,reserve_early=True,
                  reserve_middle=True,require_middle=False)
        opts=allocation.allocation_options(dict(opts,name='C29'))
        self.assertFalse(opts['require_middle'])
        self.assertTrue(opts['reserve_middle'])
        self.assertIs(allocate_c29.forecast,allocate_c28.forecast)
        self.assertIs(allocate_c29.prepare,allocate_c28.prepare)
        self.assertIs(allocate_c29.selection,allocate_c28.selection)
        self.assertIs(allocate_c29.PRIMARY,allocate_c28.PRIMARY)
