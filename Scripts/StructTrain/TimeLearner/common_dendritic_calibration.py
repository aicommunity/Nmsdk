"""Pre-check a common calibration with access to the released files only.

The independent reader still owns verification of the full allocation and
the final decision to release its test copy. This module has no test inputs,
file discovery, parameter search or launcher.
"""
from hashlib import sha256
import json

from . import common_temporal_comparison as common
from .common_dendritic_window import decode


def _released(raw, expected):
    common.require(type(raw) is bytes and sha256(raw).hexdigest() == expected,
                   'calibration release changed')
    row = json.loads(raw)
    common.require(common.digest(row) == expected, 'noncanonical calibration release')
    return row


class Calibration:
    """One reference, one midpoint and two separate cold passes, in order."""

    def __init__(self, commitment, fingerprint, target_bytes, panel_bytes, trained):
        info = _released(commitment, fingerprint)
        common.require(info['protocol'] == common.VERSION and common.valid_id(info['design'])
                       and common.valid_id(trained), 'calibration identity')
        self.protocol = info['design']
        self.trained = trained
        goal = decode(_released(target_bytes, info['train']))
        raw = _released(panel_bytes, info['calibration'])
        common.require(type(raw) is list and len(raw) == 17, 'calibration roster')
        self.panel = tuple(decode(r) for r in raw)
        common.require(self.panel.count(goal) == 1 and len(set(self.panel)) == 17,
                       'calibration duplicate or missing target')
        self.target = self.panel.index(goal)
        common.require(sum(common.near_target(p, goal) for p in self.panel if p != goal) == 8,
                       'calibration strata')
        self.phase = 'reference'
        self._recordings = []
        self._runs = set()

    def _read(self, rows, model, threshold, phase):
        common.require(self.phase == phase, 'calibration phase')
        # A failed check ends the sequence. A new measurement is never requested here.
        self.phase = 'stopped'
        rows = list(rows)
        ids = [r.recording for r in rows]
        runs = {r.run for r in rows}
        common.require(len(set(ids)) == len(ids) and not set(ids).intersection(self._recordings),
                       'calibration window reused')
        common.require(not runs.intersection(self._runs), 'cold pass reused a run')
        observations = common.read_panel(self.panel, rows, model, threshold)
        self._recordings.extend(ids)
        self._runs.update(runs)
        return rows, observations

    def reference(self, rows):
        _, observations = self._read(rows, self.trained, 1., 'reference')
        common.require(all(not o['spikes'] for o in observations), 'active characterization')
        self.upper = observations[self.target]['after']
        self.lower = max([observations[self.target]['before']] +
                         [max(x['before'],x['after']) for i,x in enumerate(observations)
                          if i != self.target])
        midpoint = (self.lower+self.upper)/2
        common.require(0 < midpoint and self.lower < midpoint < self.upper, 'no verified gap')
        self.threshold = midpoint
        self._reference = observations
        self.phase = 'candidate'
        return midpoint

    def _pass(self, rows, fitted, phase):
        data, observed = self._read(rows, fitted, self.threshold, phase)
        common.require(fitted != self.trained, 'threshold not applied')
        for slot, x in enumerate(observed):
            common.require(x['early'] == 0 and x['late'] == int(slot == self.target),
                           'calibration error')
        # The common reader already checks the source, spacing and output
        # waveform. Also require identical potentials and clocks after restart.
        signals = {x.slot:(x.time, x.source, x.output, x.potential) for x in data}
        return observed, signals

    def candidate(self, rows, fitted):
        common.require(self.phase == 'candidate', 'calibration phase')
        self._first, self._signals = self._pass(rows, fitted, 'candidate')
        self.fitted = fitted
        self.phase = 'confirmation'

    def confirmation(self, rows):
        common.require(self.phase == 'confirmation', 'calibration phase')
        second, signals = self._pass(rows, self.fitted, 'confirmation')
        common.require(second == self._first and signals == self._signals,
                       'calibration changed')
        self.phase = 'checked'
        return dict(protocol=self.protocol, trained=self.trained, graph=self.fitted,
                    threshold=self.threshold, lower=self.lower, upper=self.upper,
                    calibration=common.digest([self._reference,self._first,second]),
                    recordings=list(self._recordings))
