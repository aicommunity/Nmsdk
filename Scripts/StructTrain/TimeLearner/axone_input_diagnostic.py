"""Development diagnostic for one bounded correction of both internal delays.

A perturbation before the common segment can affect later pulses as well.
The diagnostic level covers the four input perturbations after transmission.
Keep isolated-onset maxima visible even if one exceeds the target. This
result cannot replace a PacketDesign or certify calibration or recognition.
"""
from dataclasses import dataclass, replace
from math import isfinite
from typing import Iterable

from . import axone_third_delay as delay
from .axone_mean_arrivals import ArrivalProposal
from .axone_mean_threshold import _TOL, _midpoint, _response
from .axone_mean_timing import Sample
from .axone_packet_design import Trial, _check_request, prepare


@dataclass(frozen=True)
class InputDiagnostic:
    trial: Trial
    initial: ArrivalProposal
    corrections: tuple[int, int]
    delays: tuple[int, ...]
    peak: float
    peak_tick: int
    early: float
    isolated: tuple[float, ...]
    transmitted: tuple[float, ...]
    level: float
    crossing: int
    margin: float

    @property
    def isolated_margin(self) -> float:
        return min(self.peak - self.level, self.level - max(self.early, *self.isolated))


def _rounded_step(minus, plus):
    """Round only when both vertex limits lie strictly in one rounding bin."""
    if not isfinite(minus) or not isfinite(plus):
        raise ValueError("invalid onset losses")
    if min(minus, plus) > 2. * _TOL:
        return 0
    # Losses share the central peak, hence the uncertainty in their
    # difference is 2*TOL, and in their sum it is 4*TOL.
    curvature = minus + plus
    if curvature <= 4. * _TOL or min(minus, plus) >= -2. * _TOL:
        raise ValueError("unresolved onset correction")
    magnitude = abs(minus - plus)
    lo = (magnitude - 2. * _TOL) / (2. * (curvature + 4. * _TOL))
    hi = (magnitude + 2. * _TOL) / (2. * (curvature - 4. * _TOL))
    step = 1 if hi < 1.5 else 2
    if not step - .5 < lo <= hi < step + .5:
        raise ValueError("uncertain or excessive onset correction")
    return step if plus < minus else -step


def _steps(peak, neighbours):
    a, b, c, d = neighbours
    return _rounded_step(peak - a, peak - b), _rounded_step(peak - c, peak - d)


def _apply(initial, steps):
    second, third = steps
    d = tuple(x + y for x, y in zip(initial.delays, (0, second, third, 0)))
    if not all(40 <= x <= 12000 for x in d):
        raise ValueError("corrected delay out of bounds")
    if initial.onsets[-1] + max(d) - 40 + 27 > 30000:
        raise ValueError("truncated corrected response")
    return replace(initial, delays=d)


def diagnose(samples: Iterable[Sample], center: tuple[int, ...], *, request: dict,
             gain: float, stem_threshold: float, archive_sha256: str) -> InputDiagnostic:
    """Compare two sets of four predictions, using one silent initial trace.

    The caller authenticates the recording. It must match the request from
    prepare(..., resolve_internal=True), including the nominal four 40-tick
    delays. The local estimate and the full initial prediction must agree.
    Each correction applies to every pulse of its branch, exactly once.
    """
    trial = prepare(center, gain=gain, stem_threshold=stem_threshold,
                    archive_sha256=archive_sha256, resolve_internal=True)
    _check_request(trial.request(), request)
    initial, local, neighbours = delay._local_prediction(samples)
    if any(tuple(t + 80 for t in r.original_edges[::2]) != initial.onsets
           for r in trial.transfers):
        raise ValueError("receiver and stem disagree")
    steps = _steps(local, neighbours)
    target, peak, early, isolated = delay._predict(initial)
    if peak - early <= 2. * _TOL:
        raise ValueError("unresolved initial early peak")
    if (abs(local - peak) > _TOL
            or any(abs(u - v) > _TOL for u, v in zip(neighbours, isolated))
            or steps != _steps(peak, isolated)):
        raise ValueError("local and full estimates disagree")

    adjusted = _apply(initial, steps)
    if adjusted.delays != initial.delays:
        target, peak, early, isolated = delay._predict(adjusted)
    transmitted = []
    for row in trial.transfers:
        starts = tuple(k + 80 for k in row.shifted_edges[::2])
        transmitted.append(max(_response(starts, adjusted.delays)))
    level = _midpoint(peak, early, transmitted)
    crossing = next(t for t, x in enumerate(target) if x >= level)
    margin = min(peak - level, level - max(early, *transmitted))
    if (margin <= _TOL or target[crossing] - level <= _TOL
            or max(target[:crossing], default=0.) >= level - _TOL):
        raise ValueError("unresolved input diagnostic crossing")
    return InputDiagnostic(trial, initial, steps, adjusted.delays, peak, target.index(peak),
                           early, isolated, tuple(transmitted), level, crossing, margin)
