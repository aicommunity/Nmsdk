"""Protocol and arithmetic controls. No model or training is run here."""
import unittest

from ..dendr_postrestore import assess_pass
from ..sample_timing import check_record_clock, compare_timing, grid_rule, record_timing
from ..native_evidence import EvidenceError


def protocol(revision="test/sample-grid-v1/1/10000"):
    return dict(revision=revision, schema_version=5, origin_stimulus_id="p0",
                maximum_sample_gap=.00005, stimulus_profile=dict(frequency_hz=20000))


def sample(origin, first, last=None):
    if last is None:
        last = first
    return dict(raw_trials=[dict(actual_specification=dict(
        stimulus_profile=dict(frequency_hz=20000), maximum_samples=30001, maximum_sample_gap=.00005),
        actual_stimuli=[dict(id="p0", time=origin / 20000, frame_index=origin)])],
        measurement=dict(actual_origin_time=origin / 20000, actual_peak=dict(
            first_sample=first, last_sample=last, time=first / 20000, plateau_end=last / 20000),
            arrival=first / 20000 - origin / 20000, plateau_end=last / 20000 - origin / 20000))


class SampleGridTimingTests(unittest.TestCase):
    def test_separate_origins_and_plateau(self):
        p = protocol()
        self.assertEqual(record_timing(p, .0001, sample(30, 43), sample(20, 35)),
                         (-.0001, -.0001, True))
        self.assertEqual(record_timing(p, .0001, sample(30, 43), sample(20, 35, 36)),
                         (-.00015, -.0001, False))
        anchor = sample(10, 21, 39)
        self.assertEqual(record_timing(p, .0001, anchor, anchor, self_reference=True), (0., 0., True))

    def test_declared_tolerance_is_exact_and_legacy_is_continuous(self):
        p = protocol("test/sample-grid-v1/3/40000")
        self.assertFalse(record_timing(p, .000075, sample(0, 3), sample(0, 5))[2])
        self.assertTrue(record_timing(p, .000075, sample(0, 4), sample(0, 5))[2])
        with self.assertRaises(EvidenceError):
            grid_rule(p, .0001)
        for tag in ("v1/1/0", "v2/1/10000", "v1/01/10000", "v1/1/10/2"):
            with self.assertRaises(EvidenceError):
                grid_rule(protocol("test/sample-grid-" + tag))
        m = dict(arrival=.026150000000001228, plateau_end=.026150000000001228)
        a = dict(arrival=.026250000000004547, plateau_end=.026250000000004547)
        self.assertFalse(compare_timing(None, .0001, m, a, None, None)[2])
        self.assertTrue(compare_timing(grid_rule(protocol()), .0001, m, a, (523, 523), (525, 525))[2])

    def test_invalid_frame_frequency_or_dropped_sample(self):
        p = protocol()
        row = sample(1, 4)
        trace = dict(event_frames=[1], times=[i/20000 for i in range(7)])
        peak = row["measurement"]["actual_peak"]
        check_record_clock(p, row, trace, peak, 0)
        trace["times"][2] = trace["times"][1]
        with self.assertRaises(EvidenceError):
            check_record_clock(p, row, trace, peak, 0)
        with self.assertRaises(EvidenceError):
            record_timing(p, .0001, row, sample(10, 9))
        row["raw_trials"][0]["actual_specification"]["stimulus_profile"]["frequency_hz"] = 2000
        with self.assertRaises(EvidenceError):
            record_timing(p, .0001, row, sample(1, 4))

    def test_postrestore_requires_every_path_in_each_pass(self):
        values = [dict(raw_potential=1., arrival=.1, plateau_end=.1, grid=(10, 10)) for _ in range(4)]
        check = lambda: assess_pass([1.]*4, values, relative=0., sync=.0001, protocol=protocol())
        self.assertTrue(check()["within_tolerance"])
        values[2]["grid"] = (7, 9)
        self.assertFalse(check()["within_tolerance"])
        del values[2]["grid"]
        with self.assertRaises(EvidenceError):
            check()
