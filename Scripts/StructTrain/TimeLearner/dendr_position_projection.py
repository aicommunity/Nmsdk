"""One spatial correction before balancing the distal capacitance.

Gaps are differences of complete subthreshold maxima (target minus foil).
The four development foils move either middle pulse one tick in either
direction. A projection only resolves the initially violated constraints.
Opposite shifts may still need capacitance correction and a fresh check.
"""
from dataclasses import dataclass
from math import floor, isfinite
from typing import Callable


@dataclass(frozen=True)
class Placement:
    length: int
    limiting: tuple[int, ...]
    steps: tuple[int, ...]
    gaps: tuple[float, ...]


def _gaps(values: tuple[float, ...], count: int) -> None:
    if (type(values) is not tuple or len(values) != count
            or any(type(v) not in (int, float) or not -1. < v < 1. for v in values)):
        raise ValueError("finite subthreshold gaps required")


def project(length: int, middle: int, original: tuple[float, ...],
            measure: Callable[[int, tuple[int, ...]], tuple[float, ...]],
            *, tolerance: float = 4.e-10) -> Placement:
    """Predict one inward displacement using one neighbouring position.

    measure(length, indices) computes the requested gaps in index order.
    If moving a single section suffices, only missing gaps are requested.
    A failed direct check stops the proposal. No other lengths are tried.
    """
    if (type(length) is not int or type(middle) is not int
            or not 1 < middle < length - 1):
        raise ValueError("inward step would overlap the middle path")
    if type(tolerance) not in (int, float) or not 0. < tolerance < .5:
        raise ValueError("invalid potential tolerance")
    _gaps(original, 4)
    margin = 2. * tolerance
    limiting = tuple(i for i, gap in enumerate(original) if gap <= margin)
    if not limiting:
        raise ValueError("no correction required")

    first = measure(length - 1, limiting)
    _gaps(first, len(limiting))
    steps = []
    for i, value in zip(limiting, first):
        slope = value - original[i]
        if slope <= 0.:
            raise ValueError("inward step does not improve a limiting gap")
        distance = (margin - original[i]) / slope
        if not isfinite(distance) or distance >= 8.:
            raise ValueError("projection exceeds eight sections")
        steps.append(1 if value > margin else max(2, floor(distance) + 1))

    shift = max(steps)
    proposed = length - shift
    if proposed <= middle:
        raise ValueError("projection would overlap the middle path")

    known = dict(zip(limiting, first)) if shift == 1 else {}
    missing = tuple(i for i in range(4) if i not in known)
    if missing:
        other = measure(proposed, missing)
        _gaps(other, len(missing))
        known.update(zip(missing, other))
    if any(known[i] <= margin for i in limiting):
        raise ValueError("direct check failed for a limiting gap")
    return Placement(proposed, limiting, tuple(steps), tuple(known[i] for i in range(4)))
