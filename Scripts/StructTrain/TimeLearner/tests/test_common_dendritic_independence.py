"""Synthetic fixtures only. Neither the allocation nor any measured data are read."""
from dataclasses import replace
from unittest import TestCase

from .. import common_temporal_comparison as common
from ..common_dendritic_independence import confirm_independence, history_digest
from .test_common_temporal_comparison import EXCLUDED, FITTED, TRAINED, synthetic, traces


class SharedIndependence(TestCase):
    @classmethod
    def setUpClass(cls):
        d = synthetic()
        cls.probe = common.packet((20, 170, 316, 520))
        cls.other = common.packet((20, 170, 317, 520))
        cls.clean = replace(d, test=tuple(cls.other if p == cls.probe else p for p in d.test))
        cls.history = (common.packet((20, 97, 255, 520)),)
        cls.groups = tuple([replace(t, run=common.digest([phase, t.slot]))
                            for t in traces(d, d.calibration, phase)]
                           for phase in ('reference', 'candidate', 'confirmation'))

    def check(self, design, **overrides):
        pin = design.verify(EXCLUDED)
        result = common.calibrate(design, pin, EXCLUDED, TRAINED, FITTED, *self.groups)
        admission = common.digest(result)
        args = dict(design=design, fingerprint=pin, excluded=EXCLUDED,
                    trained=TRAINED, fitted=FITTED, admission_sha=admission,
                    reference=self.groups[0], candidate=self.groups[1],
                    confirmation=self.groups[2], development=self.history,
                    development_sha=history_digest(self.history))
        args.update(overrides)
        self.assertEqual(confirm_independence(**args), admission)

    def test_unchanged_control(self):
        self.check(self.clean, development=iter(self.history * 2))

    def test_inner_shift_and_prefix(self):
        with self.assertRaisesRegex(ValueError, '^independent input already used$'):
            self.check(synthetic())
        # 20 + 20 + (520 - 315) aligns the third arrival with the pair midpoint.
        prefix = common.packet((20, 60, 245, 520))
        with self.assertRaisesRegex(ValueError, '^independent input already used$'):
            self.check(replace(self.clean, test=(prefix,) + self.clean.test[1:]))

    def test_development_exposure_by_each_encoding(self):
        history = (self.other, replace(self.other, ticks=(20, 90, 275, 520)),
                   replace(self.other, isi=self.history[0].isi),
                   common.packet((25, 175, 322, 525)))
        for p in history:
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, 'already used'):
                self.check(self.clean, development=[p], development_sha=history_digest([p]))

    def test_missing_or_changed_history(self):
        with self.assertRaisesRegex(ValueError, 'empty additional history'):
            history_digest([])
        for rows in ((), (self.probe,)):
            with self.assertRaisesRegex(ValueError, 'history mismatch'):
                self.check(self.clean, development=rows)

    def test_wrong_assignment_or_admission(self):
        with self.assertRaisesRegex(ValueError, 'declaration'):
            self.check(self.clean, fingerprint=synthetic().verify(EXCLUDED))
        with self.assertRaisesRegex(ValueError, 'unconfirmed calibration'):
            self.check(self.clean, admission_sha='0' * 64)

    def test_incomplete_pass_precedes_collision_check(self):
        with self.assertRaisesRegex(ValueError, 'unaccounted window'):
            self.check(synthetic(), confirmation=self.groups[2][:-1])
