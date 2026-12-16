"""Shift one measured, silent receiver mean to predict a new set of delays.

Only for the symmetric 20 kHz receiver used in the development experiments.
The caller must check the four paths are identical and at rest. The second
delay element stays at 40 ticks. A changed first delay translates the entire
response of a path, including any residual excitation between pulses.

A mean cannot establish path symmetry or predict how the common stem will
respond to another packet. Each input requires its own silent recording.
"""
from dataclasses import dataclass
from math import fsum, isfinite
from typing import Iterable

from .axone_mean_arrivals import infer_arrivals
from .axone_mean_threshold import _LAST, _TOL
from .axone_mean_timing import Sample


@dataclass(frozen=True)
class MeanReplay:
    """Samples through the tick before feedback, or the whole silent window."""
    potential: tuple[float, ...]
    crossing: int | None


def replay(samples: Iterable[Sample], *, initial: tuple[int, ...], frequency: int,
           threshold: float, delays: tuple[int, ...], level: float) -> MeanReplay:
    """Validate the initial record and predict a prefix for a fixed level.

    The initial recording has threshold 1 and four 40-tick delays. The new
    level is supplied by the caller. Reject a crossing that cannot be resolved
    within the measurement tolerance. Feedback starts two ticks after onset
    for this receiver. No repeat-spike or calibration claim is made.
    """
    if (type(delays) is not tuple or len(delays) != 4
            or any(type(t) is not int or not 40 <= t <= 12000 for t in delays)):
        raise ValueError("invalid replay delays")
    if type(level) not in (int, float) or not 0. < level <= 1. or not isfinite(level):
        raise ValueError("invalid replay level")

    values = []

    def recording():
        for sample in samples:
            values.append(sample.potential)
            yield sample

    original = infer_arrivals(recording(), initial=initial, frequency=frequency,
                              threshold=threshold)
    offsets = tuple(d - start for d, start in zip(delays, initial))
    if original.onsets[-1] + max(offsets) + 27 > _LAST:
        raise ValueError("truncated replay")

    result = []
    crossing = None
    for k in range(_LAST + 1):
        value = fsum(values[k - d] for d in offsets if k >= d) / 4.
        result.append(value)
        if crossing is not None:
            break
        if abs(value - level) <= _TOL:
            raise ValueError(f"unresolved crossing at tick {k}")
        if value > level:
            crossing = k
    return MeanReplay(tuple(result), crossing)
