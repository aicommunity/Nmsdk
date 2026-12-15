"""Compare terminal events to a retained four-branch alignment.

This diagnostic is for a receiver with a fixed fourth path and one
simultaneously delivered feedback edge per terminal. It needs a trusted
aligned observation of the same packet. It is not a local learning rule
and does not edit the physical delays or infer a target from a test panel.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ArrivalPrefix:
    """Rising edges seen on one terminal up to and including feedback."""
    arrivals: tuple[int, ...]
    feedback: int

    def __post_init__(self):
        if type(self.feedback) is not int or self.feedback < 0:
            raise ValueError("feedback tick")
        a = self.arrivals
        if type(a) is not tuple or not 1 <= len(a) <= 4:
            raise ValueError("missing or extra arrival")
        if (any(type(t) is not int or not 0 <= t <= self.feedback for t in a)
                or any(x >= y for x, y in zip(a, a[1:]))):
            raise ValueError("noncausal or unordered prefix")


def _signature(paths):
    if (type(paths) is not tuple or len(paths) != 4
            or not all(isinstance(p, ArrivalPrefix) for p in paths)):
        raise ValueError("four terminal prefixes required")
    if len({p.feedback for p in paths}) != 1:
        raise ValueError("unsynchronized feedback")
    # Keep every inter-arrival interval. A different prefix length can
    # indicate that the feedback edge selected a different pulse.
    spacing = tuple(tuple(y - x for x, y in zip(p.arrivals, p.arrivals[1:]))
                    for p in paths)
    fixed = paths[-1].arrivals[-1]
    relative = tuple(p.arrivals[-1] - fixed for p in paths[:-1])
    return spacing, relative


def correction(aligned: tuple[ArrivalPrefix, ...],
               observed: tuple[ArrivalPrefix, ...]) -> tuple[int, int, int, int]:
    """Propose at most one tick on one branch, under a single-error assumption.

    A common shift of the delivery time cancels while arrival membership
    stays the same. A positive change requests a longer delay. Zero means
    matching alignment. Refuse ambiguous data instead of treating it as a
    successful match. No inference is made about events after feedback.
    """
    before, offsets = _signature(aligned)
    after, current = _signature(observed)
    if before != after:
        raise ValueError("arrival prefix changed")
    delta = tuple(t - u for t, u in zip(offsets, current))
    if sum(abs(v) for v in delta) > 1:
        raise ValueError("not a single one-tick displacement")
    return (*delta, 0)
