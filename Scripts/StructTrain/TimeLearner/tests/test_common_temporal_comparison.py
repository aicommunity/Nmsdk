"""Synthetic traces only. No generator seed or research data are used here."""
from dataclasses import replace
import unittest

from ..common_temporal_comparison import (
    Design, END, HZ, WIDTH, Trace, calibrate, compare, digest, evaluate, packet,
)

TRAINED, FITTED = digest("original"), digest("fitted")
TIME = tuple(i/HZ for i in range(END+1))
ZERO = (0.,)*(END+1)
EXCLUDED = (packet((20, 100, 270, 520)),)


def signal(onsets, level=1., width=1):
    samples = list(ZERO)
    for k in onsets:
        samples[k:k+width] = [level]*width
    return tuple(samples)


def synthetic():
    control = packet((20, 170, 315, 520))
    near = [packet((20, 170+j, 316, 520)) for j in range(-12, 12)]
    other = [packet((20, 90+j, 301, 520)) for j in range(24)]
    return Design(control, tuple(near[:8]+[control]+other[:8]),
                  tuple(other[8:]+[control]+near[8:]))


def traces(design, panel, phase):
    for i, p in enumerate(panel):
        target = p == design.target
        silent = phase == "reference"
        yield Trace(i, digest("cold" if phase == "cold" else "hot"), digest([phase, i]),
                    TRAINED if silent else FITTED, 1. if silent else .5, p.isi,
                    TIME, signal(p.ticks, width=WIDTH),
                    signal([520]) if target and not silent else ZERO,
                    signal([524], .75 if target else .25))


class CommonComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = cls.d = synthetic()
        cls.checksum = d.verify(EXCLUDED)
        cls.panels = [list(traces(d, d.calibration, phase))
                      for phase in ("reference", "candidate", "confirmation")]
        cls.gate = calibrate(d, cls.checksum, EXCLUDED, TRAINED, FITTED, *cls.panels)
        cls.samples = list(traces(d, d.test, "validation"))
        cls.cold = list(traces(d, d.test, "cold"))[16]

    def read(self, samples, cold, **kwargs):
        return evaluate(self.d, self.checksum, EXCLUDED, self.gate,
                        digest(self.gate), samples, cold, **kwargs)

    def test_explicit_reference_threshold(self):
        ref = [replace(row, threshold=.99) for row in self.panels[0]]
        args = (self.d, self.checksum, EXCLUDED, TRAINED, FITTED, ref, *self.panels[1:])
        self.assertEqual(calibrate(*args, reference_threshold=.99), self.gate)
        with self.assertRaisesRegex(ValueError, "threshold"):
            calibrate(*args)
        ref[-1] = replace(ref[-1], threshold=1.)
        with self.assertRaisesRegex(ValueError, "threshold"):
            calibrate(*args, reference_threshold=.99)

    def test_training_floor(self):
        elevated_rows = [[replace(t, threshold=.6875) for t in group] for group in self.panels[1:]]
        args = (self.d, self.checksum, EXCLUDED, TRAINED, FITTED, self.panels[0], *elevated_rows)
        elevated = calibrate(*args, training_floor=.625)
        self.assertEqual(elevated['lower'], .625)
        self.assertEqual(elevated['threshold'], .6875)
        for floor in (.75, float('nan'), -.5):
            with self.assertRaisesRegex(ValueError, 'training floor'):
                calibrate(*args, training_floor=floor)

    def test_cold_is_separate(self):
        result = self.read(reversed(self.samples), self.cold)
        self.assertTrue(result["complete"])
        self.assertEqual((result["negatives"], result["false_positives"]), (32, 0))
        self.assertEqual(result["target"]["late"], 1)
        self.assertFalse(self.read(self.samples, None)["complete"])
        self.assertFalse(self.read(self.samples, replace(self.cold, output=ZERO))["cold_equal"])
        with self.assertRaisesRegex(ValueError, "cold process"):
            self.read(self.samples, replace(self.cold, run=self.samples[0].run))

    def test_shifted_and_binary_history(self):
        shifted = packet(tuple(x+3 for x in self.d.target.ticks))
        duplicate = replace(shifted, ticks=(23, 164, 330, 523), isi=self.d.test[0].isi)
        for previous in (shifted, duplicate):
            with self.assertRaisesRegex(ValueError, "reused input"):
                self.d.verify((previous,))

    def test_short_archived_interval_does_not_relax_new_grid(self):
        old = packet((20, 41, 270, 520))
        self.assertNotEqual(self.checksum, self.d.verify(EXCLUDED+(old,)))
        with self.assertRaisesRegex(ValueError, "input grid"):
            replace(self.d, test=(old,)+self.d.test[1:]).verify(EXCLUDED)

    def test_roles(self):
        d = self.d
        with self.assertRaisesRegex(ValueError, "reused input"):
            replace(d, test=(d.calibration[-1],)+d.test[1:]).verify(EXCLUDED)
        with self.assertRaisesRegex(ValueError, "panel roster"):
            replace(d, calibration=d.calibration[:-1]).verify(EXCLUDED)
        with self.assertRaisesRegex(ValueError, "negative strata"):
            replace(d, test=(packet((20, 173, 313, 520)),)+d.test[1:]).verify(EXCLUDED)

    def test_window_loss(self):
        rows = self.samples[1:]
        with self.assertRaisesRegex(ValueError, "unaccounted"):
            self.read(rows, self.cold)
        outcome = self.read(rows, self.cold, missing=[(0, "aborted")])
        self.assertFalse(outcome["complete"])
        self.assertEqual(outcome["negatives"], 31)
        self.assertEqual(outcome["observed"][0], {"missing": "aborted"})

    def test_invalid_inputs(self):
        for changes, reason in [
                (dict(threshold=.6), "threshold"), (dict(graph=TRAINED), "model"),
                (dict(isi=self.samples[1].isi), "intervals"), (dict(slot=1), "intervals"),
                (dict(time=TIME[:-1]), "incomplete"), (dict(time=ZERO), "sample grid"),
                (dict(recording=self.panels[0][0].recording), "test window reused"),
                (dict(source=ZERO), "realized input")]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.read([replace(self.samples[0], **changes)]+self.samples[1:], self.cold)
        with self.assertRaisesRegex(ValueError, "frozen calibration"):
            evaluate(self.d, self.checksum, EXCLUDED+(packet((20, 74, 140, 520)),),
                     self.gate, digest(self.gate), self.samples, self.cold)
        with self.assertRaisesRegex(ValueError, "slot"):
            self.read(self.samples+[replace(self.samples[0], recording=digest("extra"))], None)

    def test_false_and_early(self):
        rows = self.samples.copy()
        rows[0] = replace(rows[0], output=signal([100, 600]))
        rows[16] = replace(rows[16], output=signal([519, 521, END]))
        r = self.read(rows, self.cold)
        self.assertEqual(r["false_positives"], 1)
        self.assertEqual((r["target"]["early"], r["target"]["late"]), (1, 2))
        self.assertTrue(r["target"]["repeat"])
        self.assertFalse(r["cold_equal"])

    def test_no_calibration_reuse_or_gap(self):
        ref, a, b = self.panels
        with self.assertRaisesRegex(ValueError, "window reused"):
            calibrate(self.d, self.checksum, EXCLUDED, TRAINED, FITTED, ref, a, a)
        changed = [replace(ref[0], potential=signal([9], .75))]+ref[1:]
        with self.assertRaisesRegex(ValueError, "no verified gap"):
            calibrate(self.d, self.checksum, EXCLUDED, TRAINED, FITTED, changed, a, b)
        with self.assertRaisesRegex(ValueError, "frozen calibration"):
            evaluate(self.d, self.checksum, EXCLUDED, dict(self.gate, threshold=.6),
                     digest(self.gate), self.samples, self.cold)

    def test_paired_responses(self):
        rows = self.samples.copy()
        for i in [3, 4]:
            rows[i] = replace(rows[i], output=signal([100]))
        a = self.read(rows, self.cold)
        self.assertEqual(a["by_group"]["other"]["false_positives"], 2)
        graph = digest("other graph")
        gate = dict(self.gate, graph=graph)
        second = [replace(row, graph=graph) for row in self.samples]
        for i in [4, 17]:
            second[i] = replace(second[i], output=signal([530]))
        b = evaluate(self.d, self.checksum, EXCLUDED, gate, digest(gate),
                     second, replace(self.cold, graph=graph))
        self.assertEqual(b["by_group"]["near"]["false_positives"], 1)
        result = compare(self.d, EXCLUDED, a, b)
        self.assertEqual(result["negative_responses"],
                         dict(both=1, dendrite=1, axon=1, neither=29))
        self.assertEqual(len(result["pairs"]), 33)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            compare(self.d, EXCLUDED, a, dict(b, complete=False))
        with self.assertRaisesRegex(ValueError, "same classifier"):
            compare(self.d, EXCLUDED, a, a)
