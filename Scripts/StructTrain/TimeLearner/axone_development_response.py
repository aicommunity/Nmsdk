"""Subthreshold prediction for the A29 development arbor, sampled at 20 kHz.

One shared active segment feeds four identical three-segment branches.
The delay elements translate both edges. Each active segment has its own
recovery state. The constants below apply only to the frozen A29 profile.
This is a forward model from rest, with no delay updates or threshold fit.
"""
from dataclasses import dataclass
from math import fsum

ARCHIVE_SHA256 = "7f130453f402fe782ab06ab3a32e45366ec3dbcf92faf3911ef8e555355fb161"
_END = 30000
_WIDTH = 20
_DELAYS = (540, 437, 286, 40)


@dataclass(frozen=True)
class Prediction:
    # Each pair gives a rising tick and the first subsequent low tick.
    terminals: tuple[tuple[int, ...], ...]
    somas: tuple[tuple[float, ...], ...]
    mean: tuple[float, ...]


def _active(edges: tuple[int, ...], *, gain: float = 2., threshold: float = .02) -> tuple[int, ...]:
    """Recover, integrate both channels and apply the stabilised threshold."""
    exc, inh = -1., 1.
    state = potential = 0.
    previous = older = False
    result = []
    index = 0
    for tick in range(_END + 1):
        if index < len(edges) and tick == edges[index]:
            index += 1
        pulse = index % 2

        # The membrane records the preceding zone output after both channels
        # run. Recovery and the channels thus consume output from tick - 2.
        feedback = gain * older
        state += (pulse - state) / (5. if older and not pulse else 20.)
        exc += (state - 1. - feedback - exc) / 5.
        inh += (1. - feedback - inh) / 5.
        drive = -threshold if previous else exc + inh
        potential += (drive - potential) / (.00144 * 20000)
        high = potential >= threshold or (previous and potential >= 0.)
        if high != previous:
            result.append(tick)
        older, previous = previous, high
    if index != len(edges) or previous:
        raise ValueError("truncated active segment")
    return tuple(result)


def _soma(edges: tuple[int, ...]) -> tuple[float, ...]:
    # The receiver's UsePulseSignal synapse is excited for exactly 20 ticks
    # per onset, independently of the observed high duration.
    starts = edges[::2]
    if len(starts) != 4 or any(b - a <= _WIDTH for a, b in zip(starts, starts[1:])):
        raise ValueError("four resolved arrivals required")
    transmitter = dendrite = soma = 0.
    remaining = 0
    samples = []
    for tick in range(_END + 1):
        if tick in starts:
            remaining = _WIDTH
        transmitter += ((1. if remaining else 0.) - transmitter) / 20.
        if remaining:
            remaining -= 1
        load = (1. / 86e6) * transmitter * 1.e7
        dendrite += .2 * (1. + load) * (load - (1. + load) * dendrite)
        soma += .2 * (dendrite - soma)
        samples.append(soma)
    return tuple(samples)


def predict(ticks: tuple[int, ...], *, archive_sha256: str) -> Prediction:
    """Four onsets in the development window, with the original threshold 1."""
    if archive_sha256 != ARCHIVE_SHA256:
        raise ValueError("A29 development profile required")
    if (type(ticks) is not tuple or len(ticks) != 4
            or any(type(t) is not int for t in ticks)
            or ticks[0] < 20 or ticks[-1] > 520
            or any(b - a < 40 for a, b in zip(ticks, ticks[1:]))):
        raise ValueError("four ordered development pulse ticks required")

    edges = tuple(t for a in ticks for t in (a, a + _WIDTH))
    # All four branches start at rest. The two fixed translations commute
    # with a time-invariant segment at rest, including its recovery dynamics.
    for _ in range(4):
        edges = _active(edges)
    if not edges or edges[-1] + max(_DELAYS) + 40 > _END:
        raise ValueError("missing or truncated terminal response")
    terminals = tuple(tuple(t + delay + 40 for t in edges) for delay in _DELAYS)
    somas = tuple(_soma(line) for line in terminals)
    mean = tuple(fsum(row) / 4. for row in zip(*somas))
    if not all(0. <= v < 1. for v in mean):
        raise ValueError("expected a silent receiver")
    return Prediction(terminals, somas, mean)
