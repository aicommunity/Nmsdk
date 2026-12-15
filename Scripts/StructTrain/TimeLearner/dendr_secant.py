"""Bounded interpolation of a dendritic correction between two measured states.

Both panels must use the same subthreshold protocol, clock, initial state and
packet identifiers. Only the two parameter settings may differ. The secants
predict a step, not the response at that step. Check that response separately.
"""
from dataclasses import dataclass
from math import isfinite
from sys import float_info
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Step:
    fraction: float
    margin: float
    binding: tuple[tuple[str, int], ...]
    constraints: int
    resolved: bool


# Leave room for differences of slopes (up to eight input magnitudes).
_LIMIT = float_info.max / 16.


def _finite(value):
    return type(value) in (float, int) and -_LIMIT <= value <= _LIMIT


def _envelope(lines):
    # The active slope decreases as the interpolation fraction increases.
    # Of parallel lines only the one with the least intercept is needed.
    hull = []
    for a, slope, *_ in sorted(lines, key=lambda x: (-x[1], x[0])):
        if hull and slope == hull[-1][2]:
            continue
        cross = -float('inf')
        while hull:
            start, b, prev = hull[-1]
            cross = (a - b) / (prev - slope)
            if cross > start:
                break
            hull.pop()
        hull.append((cross if hull else -float('inf'), a, slope))
    # The first non-increasing segment selects the left edge of a plateau.
    for start, _, slope in hull:
        if slope <= 0.:
            return min(1., max(0., start))
    return 1.


def propose(left: Mapping[str, Sequence[float]], right: Mapping[str, Sequence[float]],
            target: str, tick: int, *, tolerance: float = 4.e-10) -> Step:
    """Maximize the predicted minimum voltage gap on the closed unit segment.

    The target at tick competes with *all* other samples, including its own
    earlier and later samples. Either endpoint may be optimal. If the gap
    does not exceed two absolute sample errors, the proposal is unresolved.
    The input is sampled voltage, bounded to keep differences representable.
    """
    if (len(left) < 2 or set(left) != set(right) or target not in left
            or any(type(k) is not str or not k for k in left)):
        raise ValueError('matching named panels with at least one foil required')
    n = len(left[target])
    if type(tick) is not int or not 0 < tick < n - 1:
        raise ValueError('interior target tick required')
    if not _finite(tolerance) or tolerance < 0:
        raise ValueError('invalid voltage tolerance')
    names = sorted(left)
    for name in names:
        u, v = left[name], right[name]
        if len(u) != n or len(v) != n:
            raise ValueError('inconsistent observation window')
        if not all(_finite(x) for seq in (u, v) for x in seq):
            raise ValueError('invalid potential')
    lines = []
    for name in names:
        for k, (u, v) in enumerate(zip(left[name], right[name])):
            if name == target and k == tick:
                continue
            a = left[target][tick] - u
            b = right[target][tick] - v
            lines.append((a, b-a, name, k))
    t = _envelope(lines)
    margin = min(a + t*s for a, s, _, _ in lines)
    if not isfinite(margin):
        raise ValueError('nonfinite projection')
    # Include coincident constraints regardless of sort order or pruning.
    binding = tuple((name, k) for a, s, name, k in lines
                    if a + t*s <= margin + 1.e-14)
    return Step(t, margin, binding, len(lines), margin > 2.*tolerance)
