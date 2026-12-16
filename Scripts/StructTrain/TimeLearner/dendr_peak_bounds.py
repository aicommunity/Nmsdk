"""Bounds for strict peaks of a fixed, isolated synaptic drive.

Only the number of downstream, initially resting passive sections varies.
The result does not cover changing conductance, feedback or other inputs.
"""

from dataclasses import dataclass
from math import isfinite

from .dendr_shared_step import _smooth


@dataclass(frozen=True)
class PeakBounds:
    samples: int
    max_peaks: int
    bands: tuple[tuple[int, int], ...] | None

    def excludes(self, first: int, last: int) -> bool:
        """Prove absence of strict interior peaks over an inclusive tick range.

        False includes the inconclusive case. A band need not contain a peak
        at every tick, in particular when the input contains flat intervals.
        """
        if (type(first) is not int or type(last) is not int
                or not 1 <= first <= last < self.samples - 1):
            raise ValueError("expected an interior tick range")
        return self.bands is not None and all(
            hi < first or lo > last for lo, hi in self.bands)


def _turns(samples):
    prior = 0.
    direction = 0
    turns = []
    for tick, value in enumerate(samples):
        change = (value > prior) - (value < prior)
        if change and change != direction:
            direction = change
            turns.append(tick)
        prior = value
    return turns


def peak_bounds(shortest, added_sections: int) -> PeakBounds:
    """Bound peaks from the shortest path through the longest, inclusive.

    For one passive section the first differences obey
        dy[k] = .8 * dy[k-1] + .2 * dx[k].
    On a run of one input sign, the output can only turn toward that sign.
    Therefore the number of nonzero sign runs cannot increase. If both
    endpoints have the same count, every intermediate stage preserves it
    and each corresponding turn occurs no earlier than at its input.

    The trace is nonnegative, with zero initial state. The first run is
    positive. A strict peak precedes the first negative difference of its
    run by one tick. Missing turns preclude matching the two endpoints.
    """
    if type(added_sections) is not int or not 0 <= added_sections < 512:
        raise ValueError("invalid number of extra passive sections")
    values = tuple(shortest)
    if len(values) < 3 or any(type(x) not in (int, float)
                              or not 0. <= x <= 1. or not isfinite(x) for x in values):
        raise ValueError("expected a finite subthreshold trace in [0, 1]")
    early = _turns(values)
    late = _turns(_smooth(values, .2, added_sections))
    bands = None
    if len(early) == len(late) and all(a <= b for a, b in zip(early, late)):
        bands = tuple((a - 1, b - 1) for a, b in zip(early[1::2], late[1::2]))
    return PeakBounds(len(values), len(early) // 2, bands)
