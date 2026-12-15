import unittest

from ..axone_feedback_intervals import ArrivalPrefix, correction


def observed(shifts=(0, 0, 0, 0), feedback=120):
    rows = ((100,), (30, 99), (12, 49, 102), (6, 40, 74, 103))
    return tuple(ArrivalPrefix(tuple(t + d for t in row), feedback)
                 for row, d in zip(rows, shifts))


class FeedbackIntervalsTest(unittest.TestCase):
    def setUp(self):
        self.ref = observed()

    def test_alignment_is_retained_with_unequal_arrival_times(self):
        self.assertEqual(correction(self.ref, self.ref), (0, 0, 0, 0))

    def test_delayed_first_path_has_same_local_interval_as_earlier_feedback(self):
        late = observed((1, 0, 0, 0))
        earlier = observed(feedback=119)
        def last_interval(p):
            return p.feedback - p.arrivals[-1]
        self.assertEqual(last_interval(late[0]), last_interval(earlier[0]))
        self.assertEqual(correction(self.ref, earlier), (0, 0, 0, 0))
        self.assertEqual(correction(self.ref, late), (-1, 0, 0, 0))

    def test_repair_early_last_adjustable_path_and_handle_clock_shift(self):
        rel = observed((7, 7, 6, 7), feedback=125)
        self.assertEqual(correction(self.ref, rel), (0, 0, 1, 0))

    def test_include_coincident_arrival(self):
        self.assertEqual(correction(self.ref, observed(feedback=103)), (0, 0, 0, 0))

    def test_refuse_multiple_paths_large_error_or_reference_movement(self):
        for shifts in ((1, -1, 0, 0), (0, 2, 0, 0), (0, 0, 0, 1)):
            with self.assertRaisesRegex(ValueError, "single"):
                correction(self.ref, observed(shifts))

    def test_refuse_changed_prefix_membership_and_spacing(self):
        for times in ((30,), (30, 98), (30, 99, 110)):
            changed = (self.ref[0], ArrivalPrefix(times, 120), *self.ref[2:])
            with self.assertRaisesRegex(ValueError, "prefix changed"):
                correction(self.ref, changed)

    def test_require_complete_cohort_and_synchronized_feedback(self):
        with self.assertRaisesRegex(ValueError, "four"):
            correction(self.ref, self.ref[:3])
        with self.assertRaisesRegex(ValueError, "unsynchronized"):
            correction(self.ref, (*self.ref[:3], ArrivalPrefix((3,), 121)))

    def test_no_missing_duplicate_or_unseen_edge(self):
        for edges in ((), (-1,), (1, 1), (12, 11), (True,), (1.0,), (121,),
                      (1, 2, 3, 4, 5), [1]):
            with self.assertRaises(ValueError):
                ArrivalPrefix(edges, 120)
        with self.assertRaises(ValueError):
            ArrivalPrefix((0,), False)
