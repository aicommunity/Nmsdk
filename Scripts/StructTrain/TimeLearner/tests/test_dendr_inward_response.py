import unittest
from dataclasses import replace
from math import nan

from ..dendr_region_design import Layout, _trace


class InwardResponseTests(unittest.TestCase):
    packet = (20, 187, 353, 520)

    def test_exact_finite_step(self):
        for start in (Layout(4, 2, 86000000), Layout(12, 6, 63000000)):
            with self.subTest(layout=start):
                task = start, self.packet, False, False
                nominal, delta = _trace(task, with_inward=True)
                self.assertEqual(nominal, _trace(task)[0])
                other = _trace((replace(start, length=start.length - 1), *task[1:]))[0]
                self.assertEqual(len(delta), len(other))
                self.assertGreater(max(map(abs, delta)), 1.e-6)
                self.assertLess(max(abs(v + d - w) for v, d, w in zip(nominal, delta, other)),
                                4.e-10)

    def test_overlap_or_invalid_position(self):
        for length, site in ((3, 2), (6, 1), (12, 12), (5, True), (513, 25)):
            with self.subTest(length=length, site=site), self.assertRaises(ValueError):
                _trace((Layout(length, site, 86000000), self.packet, False, False),
                       with_inward=True)

    def test_only_nominal_pair(self):
        start = Layout(7, 3, 62000000)
        for setting in (dict(middle=.001), dict(distal=-.002), dict(resistance=0),
                        dict(resistance=nan), dict(resistance=86000001)):
            with self.subTest(setting=setting), self.assertRaises(ValueError):
                _trace((replace(start, **setting), self.packet, False, False),
                       with_inward=True)
        for kw in (dict(tip=9), dict(shared=True), dict(middle_contacts=1)):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                _trace((start, self.packet, False, False), with_inward=True, **kw)

    def test_distinct_return_contract(self):
        for isolated, gradients in ((True, False), (False, True)):
            with self.assertRaises(ValueError):
                _trace((Layout(7, 3, 62000000), self.packet, isolated, gradients),
                       with_inward=True)
        with self.assertRaises(ValueError):
            _trace((Layout(7, 3, 62000000), self.packet, False, False), with_inward=1)
