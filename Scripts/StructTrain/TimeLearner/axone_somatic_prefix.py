"""An initial axonal timing proposal from four subthreshold somatic traces.

The branch order already assigns pulse i to path i. The observation stops
one sample after its fourth selected peak. A full-packet integrity check
is still required before committing an edit, even for an admissible prefix.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Iterable


@dataclass(frozen=True)
class Sample:
    tick: int
    terminals: tuple[int, ...]
    potentials: tuple[float, ...]
    output: int


@dataclass(frozen=True)
class Proposal:
    observed_through: int
    onsets: tuple[int, ...]
    peaks: tuple[int, ...]
    delays: tuple[int, ...]


def observe(samples: Iterable[Sample], delays: tuple[int, ...], maximum: int,
            threshold: float) -> Proposal:
    """Align the first strict local maxima following the assigned onsets.

    All terminal streams must initially coincide. A rise must start after
    the onset, and a fall must be seen before the next onset. No peak is
    inferred from a truncated, flat-topped or discharging response.
    """
    if (type(maximum) is not int or type(delays) is not tuple or len(delays) != 4
            or any(type(d) is not int or not 1 <= d <= maximum for d in delays)
            or len(set(delays)) != 1):
        raise ValueError('four equal admissible initial delays required')
    if type(threshold) not in (int, float) or not isfinite(threshold) or threshold <= 0:
        raise ValueError('positive finite threshold required')
    onsets, peaks = [], []
    previous_level = 0
    previous_value = None
    rising = False
    for tick, sample in enumerate(samples):
        if type(sample.tick) is not int or sample.tick != tick:
            raise ValueError('consecutive sample grid from zero required')
        levels, potentials = sample.terminals, sample.potentials
        if (type(levels) is not tuple or len(levels) != 4
                or any(type(x) is not int or x not in (0, 1) for x in levels)
                or len(set(levels)) != 1 or (not tick and levels[0])):
            raise ValueError('four coincident uncensored terminal signals required')
        if (type(potentials) is not tuple or len(potentials) != 4 or
                any(type(x) not in (int, float) or not isfinite(x) for x in potentials)):
            raise ValueError('four finite somatic potentials required')
        if (type(sample.output) is not int or sample.output != 0
                or sum(potentials) * .25 >= threshold):
            raise ValueError('subthreshold prefix required')

        if levels[0] and not previous_level:
            if len(onsets) != len(peaks):
                raise ValueError('next arrival before the preceding peak was confirmed')
            onsets.append(tick)
            previous_value = potentials[len(peaks)]
            rising = False
        elif len(onsets) > len(peaks):
            value = potentials[len(peaks)]
            if value > previous_value:
                rising = True
            elif rising:
                if value == previous_value:
                    raise ValueError('ambiguous flat peak')
                peaks.append(tick - 1)
                if len(peaks) == 4:
                    new = tuple(d + peaks[-1] - k for d, k in zip(delays, peaks))
                    if max(new) > maximum:
                        raise ValueError('delay out of bounds')
                    return Proposal(tick, tuple(onsets), tuple(peaks), new)
            previous_value = value
        previous_level = levels[0]
    raise ValueError('four peaks not observed')
