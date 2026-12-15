"""Forward prediction on a fixed grid, independent of stored observations."""
import unittest

from Scripts.StructTrain.TimeLearner import dendr_input_prediction as inp
from Scripts.StructTrain.TimeLearner import dendr_amplitude_step as amp
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class InputOnly(unittest.TestCase):
    def setUp(self):
        samples = [[i / 20000, float(0 < i // 100 <= 4 and i % 100 < 20)]
                   for i in range(30001)]
        self.source = dict(frequency=20000, samples=samples)

    def test_grid(self):
        signal, edges = inp.input_series(self.source)
        self.assertEqual(edges, [100, 200, 300, 400])
        self.assertEqual(sum(signal), 80)

    def test_no_answer_channel(self):
        with self.assertRaisesRegex(EvidenceError, 'format'):
            inp.input_series(dict(self.source, soma=[]))

    def test_off_grid_and_wrong_rate(self):
        with self.assertRaisesRegex(EvidenceError, 'format'):
            inp.input_series(dict(self.source, frequency=10000))
        self.source['samples'][404][0] += 1e-6
        with self.assertRaisesRegex(EvidenceError, 'clock'):
            inp.input_series(self.source)

    def test_incomplete_pulse_or_trial(self):
        self.source['samples'][419][1] = 0
        with self.assertRaisesRegex(EvidenceError, 'pulses'):
            inp.input_series(self.source)
        self.source['samples'].pop()
        with self.assertRaisesRegex(EvidenceError, 'length'):
            inp.input_series(self.source)

    def test_feedback_model_rejected(self):
        with self.assertRaisesRegex(EvidenceError, 'high_only'):
            inp.predict(dict(threshold=.1), self.source)

    def test_rise_decay_and_physical_count(self):
        t = inp.transmitter([0, 2, 2, 0, 0], 2, 4, 2)
        self.assertEqual(t, [0., .5, .75, .5625, .421875])
        a, b, c = inp.conductances(t, [[2.], [4., 4.], [2.]])
        self.assertEqual(a, c)
        self.assertEqual([x+y for x, y in zip(*b)], a[0])
        self.assertIsNot(b[0], b[1])

    def test_invalid_signal(self):
        for args in (([-1], 2, 4), ([1], .1, 4), ([2], 1, 1),
                     ([1], 1, 0), ([float('nan')], 1, 1)):
            with self.assertRaises(EvidenceError):
                inp.transmitter(*args)

    def test_one_active_site(self):
        g = [0., 1e-8, .5e-8] + [0.]*30
        for i, site in enumerate((5, 3, 1)):
            groups = [[0.]*len(g) for _ in range(3)]
            groups[i] = g
            for y, z in zip(inp.whole(groups, 5, 3), inp.isolated(g, site)):
                self.assertAlmostEqual(y, z, places=14)


class Amplitude(unittest.TestCase):
    g = [0., 1e-8, .5e-8, 1e-9] + [0.]*45

    def test_slope(self):
        scale, h = 1.25, 1.e-5
        voltage, derivative = amp.sensitivity(self.g, 3, scale)

        def at(x):
            return inp.isolated([x*v for v in self.g], 3)

        for y, z, d, left, right in zip(voltage, at(scale), derivative,
                                        at(scale-h), at(scale+h)):
            self.assertAlmostEqual(y, z, places=14)
            self.assertAlmostEqual(d, (right-left)/(2*h), delta=1e-11)

    def test_local_solution(self):
        trace = inp.isolated([1.25*v for v in self.g], 3)
        reference = max(trace)
        scale, history = amp.solve(self.g, 3, trace.index(reference), reference, 1e-7, 2)
        self.assertLessEqual(len(history), 4)
        self.assertAlmostEqual(scale, 1.25, delta=1e-5)
        with self.assertRaisesRegex(EvidenceError, 'outside_domain'):
            amp.solve(self.g, 3, trace.index(reference), reference, 1e-7, 1.01)

    def test_no_identifiable_peak(self):
        with self.assertRaisesRegex(EvidenceError, 'local_maximum'):
            amp.solve([0.]*20, 3, 8, .1, 1e-5, 2)
        with self.assertRaisesRegex(EvidenceError, 'unstable'):
            amp.sensitivity([1e-6], 1, 1)
