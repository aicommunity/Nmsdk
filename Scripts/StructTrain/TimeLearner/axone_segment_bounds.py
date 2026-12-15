"""Bounds for one active segment in the 20 kHz A29 development profile.

Only the requested output prefix is constrained. A shift passed by this
segment can be lost in subsequent segments. Times are local to the segment,
before translation by any delay elements. No stored model is modified.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Optional

from .axone_development_response import ARCHIVE_SHA256, _active


@dataclass(frozen=True)
class Prefix:
    """Eight input edges and desired output edges through a specified rise."""

    source: tuple[int, ...]
    required: tuple[int, ...]

    def __post_init__(self):
        for edges in (self.source, self.required):
            if (type(edges) is not tuple or not edges
                    or any(type(t) is not int or not 0 <= t <= 700 for t in edges)
                    or any(a >= b for a, b in zip(edges, edges[1:]))):
                raise ValueError("ordered local edges required")
        if len(self.source) != 8 or len(self.required) not in (1, 3, 5, 7):
            raise ValueError("four inputs and a prefix ending with a rise required")


@dataclass(frozen=True)
class Bound:
    offset: float
    slope: float
    packet: int
    tick: int

    def value(self, gain: float) -> float:
        return self.offset + self.slope * gain


@dataclass(frozen=True)
class Constraints:
    """Every lower bound is strict. Upper bounds permit equality."""

    lower: tuple[Bound, ...]
    upper: tuple[Bound, ...]

    def threshold_bounds(self, gain: float) -> tuple[Bound, Bound]:
        if not isfinite(gain) or gain <= 0.:
            raise ValueError("positive feedback gain required")
        return (max(self.lower, key=lambda x: x.value(gain)),
                min(self.upper, key=lambda x: x.value(gain)))

    def gain_bounds(self) -> Optional[tuple[float, float]]:
        """Project the threshold inequalities onto gain, within +/-20%.

        Return crossed limits for a conflict, None for a contradiction
        independent of gain. The two endpoints alone do not certify a fit.
        """
        left, right = 1.6, 2.4
        for low in self.lower:
            for high in self.upper:
                # low.offset + low.slope*gain < high.offset + high.slope*gain
                slope = low.slope - high.slope
                diff = high.offset - low.offset
                if slope > 0.:
                    right = min(right, diff / slope)
                elif slope < 0.:
                    left = max(left, diff / slope)
                elif diff <= 0.:
                    return None
        return left, right


def constraints(packets: tuple[Prefix, ...], *, archive_sha256: str) -> Constraints:
    """Construct linear threshold bounds conditioned on the exact output history."""
    if archive_sha256 != ARCHIVE_SHA256:
        raise ValueError("A29 development profile required")
    if type(packets) is not tuple or not packets or not all(isinstance(p, Prefix) for p in packets):
        raise ValueError("nonempty tuple of required prefixes expected")
    # Keep the trial inside the threshold band. Synthetic bounds have no tick.
    low = [Bound(.016, 0., -1, -1)]
    high = [Bound(.024, 0., -1, -1)]
    tau = .00144 * 20000
    for index, packet in enumerate(packets):
        # Decompose membrane and zone potentials in the basis (1, gain, threshold).
        state = drive = feedback = constant = by_gain = by_threshold = 0.
        pulse = previous = older = False
        for tick in range(packet.required[-1] + 1):
            if tick in packet.source:
                pulse = not pulse
            required = not previous if tick in packet.required else previous
            # A positive gain preserves the recovery switch for this history.
            state += (pulse - state) / (5. if older and not pulse else 20.)
            drive += (state - drive) / 5.
            feedback += (-2. * older - feedback) / 5.
            constant += ((0. if previous else drive) - constant) / tau
            by_gain += ((0. if previous else feedback) - by_gain) / tau
            by_threshold += (-float(previous) - by_threshold) / tau
            # From low, rise at V >= threshold. From high, remain high at V >= 0.
            divisor = float(not previous) - by_threshold
            bound = Bound(constant / divisor, by_gain / divisor, index, tick)
            (high if required else low).append(bound)
            older, previous = previous, required
    return Constraints(tuple(low), tuple(high))


def interior_trial(packets: tuple[Prefix, ...], *, archive_sha256: str) -> Optional[tuple[float, float]]:
    """One interior (gain, threshold) pair, checked by direct integration."""
    limits = constraints(packets, archive_sha256=archive_sha256)
    span = limits.gain_bounds()
    if span is None or span[1] - span[0] <= 1.e-9:
        return None
    gain = sum(span) / 2.
    low, high = limits.threshold_bounds(gain)
    if high.value(gain) - low.value(gain) <= 8.e-10:
        return None
    threshold = (low.value(gain) + high.value(gain)) / 2.
    for packet in packets:
        observed = _active(packet.source, gain=gain, threshold=threshold)
        if observed[:len(packet.required)] != packet.required:
            raise ArithmeticError("forward result contradicts the prescribed prefix")
    return gain, threshold
