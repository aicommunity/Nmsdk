"""Passive-gap diagnostic on development inputs only."""
from dataclasses import replace
from math import fsum
import unittest
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner import dendr_passive_bound as passive
from Scripts.StructTrain.TimeLearner import dendr_region_design as region


class PassiveBoundTest(unittest.TestCase):
    layout = region.Layout(85, 74, 41211122, middle=.007603566761084679)
    center = (20, 178, 247, 520)

    def test_exclusion_includes_early_peaks(self):
        result = passive.peak_bound(self.layout, self.center, 545)
        self.assertTrue(result.excluded)
        self.assertEqual(result.refined, 147)
        self.assertAlmostEqual(result.upper, -.00021255051855578744, places=12)

    def test_feasible_layout_is_retained(self):
        layout = region.Layout(57, 18, 50224903, -.0015669598134151353, -.00018602909844616834)
        center = (20, 293, 451, 520)
        result = passive.peak_bound(layout, center, 544)
        peaks = [max(region._trace((layout, packet, False, False), middle_contacts=1)[0])
                 for packet in region._packets(center)]
        margin = peaks[0] - max(peaks[3:])
        self.assertGreater(margin, region._EPS)
        self.assertGreaterEqual(result.upper + region._EPS, margin)
        self.assertFalse(result.excluded)

    def test_adjoint_matches_direct_propagation(self):
        # A non-unit impulse response with simultaneous and delayed transfer.
        layout = region.Layout(7, 3, 38000000, -.01, .025)
        path = passive._path(layout, self.center)
        step = region.cold.step
        alpha = .2 / (1. + layout.middle)
        kernel = (.2, 0., .45, .05)
        x = [fsum(v * path.source[k-j] for j, v in enumerate(kernel) if k >= j)
             for k in range(600)]
        x = step._gate(x, path.middle, alpha, 1.e7, source=True)
        x = step._smooth(x, alpha, layout.site - 2)
        x = step._gate(x, path.near, .2, 1.e7, source=True)
        y = step._smooth(x, .2, 1)
        for k in (0, 20, 24, 266, 545):
            a = passive._coefficients(layout, path, k)
            self.assertAlmostEqual(y[k], path.bias[k] + fsum(u*v for u, v in zip(a, kernel)), 13)

    def test_zero_mass_and_different_observation_times(self):
        self.assertEqual(passive._difference(-1., [1.], [2., 3.]), -1.)
        self.assertEqual(passive._difference(-1., [1., 3.], [2.]), 2.)
        self.assertEqual(passive._difference(-1., [3., 1.], [1., 4.]), 1.)
        self.assertFalse(passive.Bound(-region._EPS, 1).excluded)

    def test_unresolved_ticks_cannot_be_ignored(self):
        with patch.object(passive, '_MAX_REFINEMENTS', 1):
            result = passive.peak_bound(self.layout, self.center, 545)
        self.assertEqual(result.refined, 0)
        self.assertFalse(result.excluded)

    def test_reject_unsupported_parameters(self):
        for layout in (None, replace(self.layout, middle=float('nan')),
                       replace(self.layout, distal=True), replace(self.layout, resistance=1),
                       replace(self.layout, site=self.layout.length)):
            with self.assertRaises(ValueError):
                passive.peak_bound(layout, self.center, 545)
        for anchor in (True, -1, 20000):
            with self.assertRaises(ValueError):
                passive.peak_bound(self.layout, self.center, anchor)
        with self.assertRaises(ValueError):
            passive.peak_bound(self.layout, (20, 230, 231, 520), 545)
