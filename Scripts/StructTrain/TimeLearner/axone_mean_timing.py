"""Initial axonal delay estimate from a complete, subthreshold mean trace.

Assumes identical initial paths, with pulse i assigned to path i. A mean
alone cannot verify that symmetry or distinguish merged arrivals. Output
is a veto, never a source of timing. No edit is applied by this module.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Iterable


@dataclass(frozen=True)
class Sample:
    tick: int
    potential: float
    output: int


@dataclass(frozen=True)
class Proposal:
    peaks: tuple[int, ...]
    delays: tuple[int, ...]
    available_at: int
    checked_through: int


def observe(samples: Iterable[Sample], delays: tuple[int, ...], maximum: int,
            threshold: float, *, last_tick: int) -> Proposal:
    """Return a proposal only after validating the entire declared window.

    last_tick is inclusive and must come from the measurement protocol.
    The fourth peak is first identifiable at the following falling sample.
    Later samples can invalidate the proposal but cannot change its delays.
    """
    if (type(maximum) is not int or type(delays) is not tuple or len(delays) != 4
            or any(type(d) is not int or not 1 <= d <= maximum for d in delays)
            or len(set(delays)) != 1):
        raise ValueError('four equal admissible initial delays required')
    if type(threshold) not in (int, float) or not isfinite(threshold) or threshold <= 0:
        raise ValueError('positive finite threshold required')
    if type(last_tick) is not int or last_tick < 8:
        raise ValueError('window too short for four peaks')

    peaks = []
    previous = 0.
    rising = False
    count = 0
    proposed = None
    for sample in samples:
        tick = sample.tick
        if type(tick) is not int or tick != count or tick > last_tick:
            raise ValueError('consecutive ticks within the declared window required')
        count += 1
        value = sample.potential
        if (type(value) not in (int, float) or not isfinite(value)
                or not 0 <= value < threshold or (tick == 0 and value != 0)):
            raise ValueError('subthreshold nonnegative trace from rest required')
        if type(sample.output) is not int or sample.output != 0:
            raise ValueError('silent output required')

        if value > previous:
            rising = True
        elif rising:
            if value == previous:
                raise ValueError('ambiguous flat peak')
            if proposed is not None:
                raise ValueError('extra peak')
            rising = False
            peaks.append(tick - 1)
            if len(peaks) == 4:
                proposed = tuple(d + peaks[-1] - k for d, k in zip(delays, peaks))
                if max(proposed) > maximum:
                    raise ValueError('delay out of bounds')
        previous = value

    if count != last_tick + 1:
        raise ValueError('incomplete window')
    if rising or proposed is None:
        raise ValueError('four fully resolved peaks required')
    return Proposal(tuple(peaks), proposed, peaks[-1] + 1, last_tick)
