"""Infer a delay proposal from the mean of four identical A28 receiver paths.

The caller must establish symmetry independently. The 20 kHz paths start
at rest with equal delays (40 ticks per element), an 86 MOhm pulse input,
one 25 pF dendritic section and a 25 pF soma. Each input onset triggers
20 ticks of excitation irrespective of the incoming pulse's high duration.
No terminal data or negative examples are used. No threshold is fitted.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Iterable

from .axone_mean_timing import Sample


@dataclass(frozen=True)
class ArrivalProposal:
    onsets: tuple[int, ...]
    delays: tuple[int, ...]
    max_error: float


@dataclass(frozen=True)
class ReceiverState:
    """Reconstructed state at the end of one tick on an initial path."""
    tick: int
    transmitter: float
    dendrite: float
    soma: float


@dataclass(frozen=True)
class ArrivalHistory:
    proposal: ArrivalProposal
    before: tuple[ReceiverState, ...]


def _advance(transmitter, dendrite, soma, bit):
    transmitter += (bit - transmitter) / 20.
    load = transmitter * (1.e7 / 86.e6)
    dendrite += .2 * (1. + load) * (load - (1. + load) * dendrite)
    soma += .2 * (dendrite - soma)
    return transmitter, dendrite, soma


def infer_arrivals(samples: Iterable[Sample], *, initial: tuple[int, ...],
                   frequency: int, threshold: float) -> ArrivalProposal:
    """Return the delay proposal after validating the complete silent trace."""
    return infer_history(samples, initial=initial, frequency=frequency, threshold=threshold).proposal


def infer_history(samples: Iterable[Sample], *, initial: tuple[int, ...],
                  frequency: int, threshold: float) -> ArrivalHistory:
    """Check a full silent window and align one onset per path to the last.

    At each tick exactly one of the two predicted soma potentials must
    agree with the measurement. Carry the corresponding model state forward
    to avoid amplifying roundoff in the measured trace by differentiation.
    This recovers excitation starts, not trailing edges or pulse widths.
    For each start at tick k, retain the model state at the end of k-1.
    These are estimates for the identical paths before changing delays.
    No partial history is returned if a later sample violates the model.
    """
    if (type(initial) is not tuple or initial != (40,) * 4
            or any(type(t) is not int for t in initial)
            or type(frequency) is not int or frequency != 20000
            or type(threshold) not in (int, float) or threshold != 1.):
        raise ValueError("unsupported development receiver settings")

    state = (0., 0., 0.)
    onsets = []
    before = []
    count = width = 0
    worst = 0.
    for sample in samples:
        tick = sample.tick
        if type(tick) is not int or tick != count or tick > 30000:
            raise ValueError("nonconsecutive or excess sample")
        count += 1
        value = sample.potential
        if (type(value) not in (float, int) or not isfinite(value)
                or not 0. <= value < threshold or (tick == 0 and value != 0.)
                or type(sample.output) is not int or sample.output != 0):
            raise ValueError("silent receiver trace from rest required")
        off = _advance(*state, 0)
        on = _advance(*state, 1)
        low = abs(value - off[2]) <= 4.e-10
        high = abs(value - on[2]) <= 4.e-10
        if low == high:
            raise ValueError(f"unresolved receiver excitation at tick {tick}")
        if high:
            if width == 0:
                if len(onsets) >= 4 or tick < 80:
                    raise ValueError("extra or premature excitation")
                onsets.append(tick)
                before.append(ReceiverState(tick - 1, *state))
            width += 1
            if width > 20:
                raise ValueError("merged or long excitation")
        elif width:
            if width != 20:
                raise ValueError("short excitation")
            width = 0
        state = on if high else off
        worst = max(worst, abs(value - state[2]))

    if count != 30001 or width or len(onsets) != 4:
        raise ValueError("complete window with four resolved excitations required")
    delays = tuple(d + onsets[-1] - k for d, k in zip(initial, onsets))
    if max(delays) > 12000:
        raise ValueError("delay out of bounds")
    proposal = ArrivalProposal(tuple(onsets), delays, worst)
    return ArrivalHistory(proposal, tuple(before))
