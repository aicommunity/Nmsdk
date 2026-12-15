import unittest

from .. import dendr_amplitude_step as amp
from .. import dendr_shared_step as step
from ..native_evidence import EvidenceError


class MiddleRegion(unittest.TestCase):
    g = [0., 1.e-8, .5e-8, 1.e-9]+[0.]*120

    def trace(self, length, u, gain):
        a = .2/u
        x = step._gate([0.]*len(self.g), [v*gain for v in self.g], a, 1.e7, source=True)
        return step._smooth(step._smooth(x, a, length-2), .2, 2)

    def test_derivative_and_proximal_boundary(self):
        for length, u in [(2, .98), (7, 1.02)]:
            y, dy = amp.sensitivity(self.g, length, 1., middle_scale=u)
            self.assertEqual(y, self.trace(length, u, 1.))
            h = 1.e-5
            l, r = (self.trace(length, u, gain) for gain in (1.-h, 1.+h))
            self.assertLess(max(abs((b-a)/(2*h)-d) for a,b,d in zip(l, r, dy)), 4.e-10)

    def test_direction_rounding_and_identity(self):
        y = self.trace(7, .99, 1.)
        k, r = y.index(max(y)), 62068322
        for gain in (1., .99, 1.01):
            v = max(self.trace(7, .99, gain))
            result = amp.middle_step(self.g, 7, .99, r, k, v)
            new = result['resistance']
            self.assertEqual(result['tick'], k)
            self.assertEqual(new, round(r/result['gain']))
            if gain == 1.:
                self.assertEqual(r, new)
            else:
                self.assertLess((new-r)*(gain-1.), 0.)
                self.assertLess(abs(max(self.trace(7, .99, r/new))-v), abs(max(y)-v)*.01)

    def test_domain_and_unresolved_peak(self):
        for args in [(self.g, 7, .99, 62068322, 2, .01),
                     (self.g, 7, .99, 62068322, 29, .5),
                     ([0.]*120, 7, .99, 62068322, 29, .01),
                     (self.g, 1, 1., 62068322, 29, .01),
                     (self.g, 7, .99, True, 29, .01),
                     (self.g, 7, .99, 62068322, 29, float('nan'))]:
            with self.assertRaises(EvidenceError):
                amp.middle_step(*args)

    def test_unstable_and_invalid_scale(self):
        for g, length, u in [(self.g, 1, .99), (self.g, 7, True), (self.g, 7, .97),
                             (self.g, 7, 1.03), ([1.e-6], 7, 1.), ([-1.e-8], 7, 1.)]:
            with self.assertRaises(EvidenceError):
                amp.sensitivity(g, length, 1., middle_scale=u)
