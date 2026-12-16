"""First-crossing diagnostic on a development panel, without changing calibration.

All peaks refer to the same subthreshold response model or silent recordings.
No inference about repeat discharges or test admission is made here.
"""
from dataclasses import dataclass
from math import isfinite

from .common_temporal_comparison import near_target, packet, require

_TOL = 4.e-10


@dataclass(frozen=True)
class ShiftMargin:
    lower: float
    upper: float
    shift_peak: float
    limiting: tuple
    midpoint: float
    midpoint_margin: float
    fixed_margin: float

    @property
    def midpoint_separates(self):
        return self.midpoint_margin > _TOL

    @property
    def fixed_separates(self):
        return self.fixed_margin > _TOL


def _packet(ticks):
    require(type(ticks) is tuple and len(ticks) == 4 and
            all(type(t) is int for t in ticks), "pulse times")
    row = packet(ticks)
    row.identities()
    return row


def _peak(x):
    require(type(x) is float and isfinite(x) and 0. <= x < 1., "silent peak")
    return x


def _peaks(rows, size, target):
    peaks = {}
    for ticks, value in rows:
        row = _packet(ticks)
        require(ticks[0] == target.ticks[0] and row != target and row not in peaks,
                "misaligned or repeated input")
        peaks[row] = _peak(value)
    require(len(peaks) == size, "missing or extra response")
    return peaks


def assess(center, *, early, late, fixed, panel, shifts):
    """Check a fixed threshold and the panel midpoint against single-tick shifts.

    Both collections contain (ticks, peak) pairs, where peak covers the whole
    negative window. Early excludes the last input tick, late includes it.
    Positive signed margins require a strict gap on both sides. A midpoint
    exists only if the original panel can be separated from the target.
    """
    goal = _packet(center)
    _peak(early)
    _peak(late)
    require(type(fixed) is float and 0. < fixed <= 1., "fixed threshold")
    negatives = _peaks(panel, 16, goal)
    require(sum(near_target(row, goal) for row in negatives) == 8, "negative strata")
    adjacent = _peaks(shifts, 4, goal)
    expected = {center[:i] + (center[i] + step,) + center[i+1:]
                for i in (1, 2) for step in (-1, 1)}
    require({row.ticks for row in adjacent} == expected, "single-tick shifts")
    for row in adjacent.keys() & negatives.keys():
        require(abs(adjacent[row] - negatives[row]) <= _TOL, "inconsistent overlap")

    lower = max(early, *negatives.values())
    require(late - lower > 2. * _TOL, "unresolved panel gap")
    midpoint = (late + lower) / 2.
    peak = max(adjacent.values())
    limiting = tuple(sorted(row.ticks for row, value in adjacent.items()
                            if peak - value <= _TOL))

    def margin(level):
        return min(late - level, level - max(lower, peak))

    return ShiftMargin(lower, late, peak, limiting, midpoint, margin(midpoint), margin(fixed))
