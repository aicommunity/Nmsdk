"""Balance opposite timing errors by changing only distal capacitance.

Values and derivatives refer to the same subthreshold trajectory from rest.
The derivative is with respect to a *relative* capacitance increment shared
by the distal sections. One candidate is verified against every sample of
the supplied development packets. A finite nonlinear check is still needed.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Response:
    values: tuple[float, ...]
    derivative: tuple[float, ...]


@dataclass(frozen=True)
class Balance:
    relative_change: float
    predicted_gap: float
    active_tick: int


def _validate(trace: Response, length: int) -> None:
    if len(trace.values) != length or len(trace.derivative) != length:
        raise ValueError("inconsistent observation length")
    if any(not isfinite(y) or not 0. <= y < 1. for y in trace.values):
        raise ValueError("subthreshold response required")
    if any(not isfinite(s) for s in trace.derivative):
        raise ValueError("nonfinite derivative")


def balance(target: Response, early: Response, late: Response,
            others: tuple[Response, ...], isolated: Response, *,
            tick: int, maximum: float = .04, tolerance: float = 4.e-10) -> Balance:
    """Intersect the two limiting lines without scanning parameter values.

    A pair with opposite slopes bounds the minimum attainable gap from
    above. Its intersection is optimal for the supplied linear model only
    if no other sample is more restrictive there. Reject other cases.
    """
    length = len(target.values)
    if type(tick) is not int or not 0 < tick < length - 1:
        raise ValueError("interior peak tick required")
    if not (0. < maximum <= .04 and 0. < tolerance < 1.):
        raise ValueError("invalid step or tolerance")
    for trace in (target, early, late, isolated, *others):
        _validate(trace, length)
    if any(s != 0. for s in isolated.derivative):
        raise ValueError("distal change affects isolated path")
    for trace in (target, isolated):
        if trace.values[tick] - max(trace.values[tick - 1],
                                   trace.values[tick + 1]) <= 2 * tolerance:
            raise ValueError("unresolved local peak")
    if any(max(trace.values) != trace.values[tick] for trace in (target, early, late)):
        raise ValueError("limiting peaks must coincide")
    left = target.derivative[tick] - early.derivative[tick]
    right = target.derivative[tick] - late.derivative[tick]
    if not (left < 0. < right or right < 0. < left):
        raise ValueError("opposite slopes required")
    denominator = left - right
    if not isfinite(denominator):
        raise ValueError("nonfinite slope difference")
    step = (early.values[tick] - late.values[tick]) / denominator
    if not abs(step) <= maximum:
        raise ValueError("step out of bounds")

    top = target.values[tick] + step * target.derivative[tick]
    bound = target.values[tick] - early.values[tick] + step * left
    if not 0. <= top < 1. or bound <= 2 * tolerance:
        raise ValueError("no resolved threshold interval")
    gap = bound
    for index, trace in enumerate((target, early, late, *others)):
        for k, (y, s) in enumerate(zip(trace.values, trace.derivative)):
            if index == 0 and k == tick:
                continue
            projected = y + step * s
            if not isfinite(projected) or projected >= 1.:
                raise ValueError("invalid projected potential")
            gap = min(gap, top - projected)
    if gap <= 2 * tolerance or gap < bound - tolerance:
        raise ValueError("another sample limits the interval")
    return Balance(step, gap, tick)
