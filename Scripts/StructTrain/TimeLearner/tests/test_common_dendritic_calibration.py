"""An isolated calibration must agree with the unchanged full reader."""
from dataclasses import replace
import json
from unittest import TestCase

from .. import common_temporal_comparison as common
from ..common_temporal_allocation import stimulus
from ..common_dendritic_calibration import Calibration
from .test_common_temporal_comparison import (
    synthetic, traces, signal, EXCLUDED, TRAINED, FITTED, ZERO,
)


def raw(obj):
    return json.dumps(obj, sort_keys=True, separators=(',',':'), allow_nan=False).encode()


class ReleasedCalibration(TestCase):
    @classmethod
    def setUpClass(cls):
        d = cls.design = synthetic()
        cls.target = stimulus(d.target)
        cls.panel = [stimulus(p) for p in d.calibration]
        cls.hint = dict(protocol=common.VERSION, design=d.verify(EXCLUDED),
                        train=common.digest(cls.target), calibration=common.digest(cls.panel))
        cls.ref, cls.first, cls.second = [
            [replace(t,run=common.digest([phase,t.slot])) for t in traces(d,d.calibration,phase)]
            for phase in ('reference','candidate','confirmation')]
        cls.expected = common.calibrate(d,cls.hint['design'],EXCLUDED,TRAINED,FITTED,
                                        cls.ref,cls.first,cls.second)

    def fresh(self, hint=None, panel=None):
        info = hint if hint is not None else self.hint
        part = self.panel if panel is None else panel
        return Calibration(raw(info),common.digest(info),raw(self.target),raw(part),TRAINED)

    def test_identical_to_full_reader(self):
        gate = self.fresh()
        self.assertEqual(gate.reference(self.ref), .5)
        gate.candidate(self.first,FITTED)
        self.assertEqual(gate.confirmation(self.second), self.expected)
        with self.assertRaisesRegex(ValueError,'phase'):
            gate.confirmation(self.second)

    def test_changed_release(self):
        with self.assertRaisesRegex(ValueError,'release changed'):
            self.fresh(panel=self.panel[::-1])
        with self.assertRaisesRegex(ValueError,'release changed'):
            Calibration(raw(self.hint),'0'*64,raw(self.target),raw(self.panel),TRAINED)

    def test_changed_roster(self):
        for part in (self.panel[:-1], [self.panel[1]]+self.panel[1:],
                     [stimulus(self.design.test[16])]+self.panel[1:],
                     [stimulus(self.design.test[0])]+self.panel[1:]):
            with self.assertRaises(ValueError):
                self.fresh(dict(self.hint,calibration=common.digest(part)), part)

    def test_no_candidate_for_tie(self):
        gate = self.fresh()
        with self.assertRaisesRegex(ValueError,'no verified gap'):
            gate.reference([replace(self.ref[0],potential=signal([100],.75))]+self.ref[1:])
        self.assertEqual(gate.lower,gate.upper)
        with self.assertRaisesRegex(ValueError,'phase'):
            gate.candidate(self.first,FITTED)

    def test_early_extra_and_missing_target(self):
        slot = self.design.calibration.index(self.design.target)
        for out in (signal([519]), signal([521,550]), ZERO):
            gate = self.fresh()
            gate.reference(self.ref)
            bad = list(self.first)
            bad[slot] = replace(bad[slot],output=out)
            with self.assertRaisesRegex(ValueError,'calibration error'):
                gate.candidate(bad,FITTED)
            with self.assertRaisesRegex(ValueError,'phase'):
                gate.confirmation(self.second)

    def test_bad_foil_or_threshold(self):
        for params in (dict(output=signal([10])),dict(threshold=.6),dict(graph=TRAINED)):
            gate = self.fresh()
            gate.reference(self.ref)
            with self.assertRaises(ValueError):
                gate.candidate([replace(self.first[0],**params)]+self.first[1:],FITTED)

    def test_reused_or_different_trace(self):
        for params in (dict(run=self.first[0].run),dict(recording=self.first[0].recording),
                       dict(potential=signal([525],.25))):
            gate = self.fresh()
            gate.reference(self.ref)
            gate.candidate(self.first,FITTED)
            with self.assertRaises(ValueError):
                gate.confirmation([replace(self.second[0],**params)]+self.second[1:])
