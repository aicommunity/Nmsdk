"""Delay and threshold proposal from the silent receiver trace in A57.

The receiver is symmetric at the initial setting. A one-tick displacement
at the input of the common segment need not cause a one-tick displacement
at a terminal. The four constructed neighbours test terminal timing only.
Validate their correspondence separately before interpreting a separation.
"""
from dataclasses import dataclass
from math import fsum, isfinite
from typing import Iterable

from .axone_development_response import _soma
from .axone_mean_arrivals import ArrivalProposal, infer_arrivals
from .axone_mean_timing import Sample

_TOL = 4.e-10
_LAST = 30000
# Order of the two internal onsets, then the sign of their displacement.
SHIFTS = ((1, -1), (1, 1), (2, -1), (2, 1))


@dataclass(frozen=True)
class ReceiverProposal:
    arrivals: ArrivalProposal
    peak_tick: int
    peak: float
    early: float
    neighbours: tuple[float, ...]
    threshold: float
    crossing: int


def _response(starts, delays):
    # A pulse-mode synapse uses 20 ticks from the rising edge. The falling
    # edge of the source cannot be inferred from this measurement.
    if (len(starts) != 4 or any(b - a <= 20 for a, b in zip(starts, starts[1:]))
            or starts[-1] + max(delays) - 40 + 20 > _LAST):
        raise ValueError("unresolved or truncated terminal excitation")
    edges = tuple(t for a in starts for t in (a, a + 20))
    path = _soma(edges)
    offsets = tuple(d - 40 for d in delays)
    return tuple(fsum(path[t - p] for p in offsets if t >= p) / 4.
                 for t in range(_LAST + 1))


def _midpoint(peak, early, neighbours):
    if (len(neighbours) != 4 or not 0. < peak < 1.
            or not all(isfinite(x) and 0. <= x < 1. for x in (early, *neighbours))):
        raise ValueError("invalid predicted maxima")
    bound = max(early, *neighbours)
    if peak - bound <= 2. * _TOL:
        raise ValueError("no resolved threshold")
    return (peak + bound) / 2.


def propose(samples: Iterable[Sample], *, initial: tuple[int, ...],
            frequency: int, threshold: float) -> ReceiverProposal:
    """Use one full trace. No measured negative response or terminal is needed."""
    a = infer_arrivals(samples, initial=initial, frequency=frequency, threshold=threshold)
    target = _response(a.onsets, a.delays)
    peak = max(target)
    early = max(target[:a.onsets[-1]])
    neighbours = []
    for index, direction in SHIFTS:
        starts = list(a.onsets)
        starts[index] += direction
        neighbours.append(max(_response(starts, a.delays)))
    level = _midpoint(peak, early, neighbours)
    crossing = next(t for t, value in enumerate(target) if value >= level)
    return ReceiverProposal(a, target.index(peak), peak, early, tuple(neighbours),
                            level, crossing)
