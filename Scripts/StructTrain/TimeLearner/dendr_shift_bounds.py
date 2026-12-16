"""Single-tick input sensitivity of the 20 kHz development branch.

The four differences are target minus displaced input at a common tick.
Their signs are local to that tick. They cannot establish peak separation,
earlier safety or a threshold. Check complete trajectories separately.
"""
from dataclasses import dataclass
from math import isfinite

from . import dendr_region_design as region

# D231 compares the error of the difference itself with this allowance.
# This is a numerical tolerance, not a floating-point interval proof.
_ATOL = 4.e-10


@dataclass(frozen=True)
class Shift:
    pulse: int  # zero-based
    offset: int
    linear: float
    quadratic: float
    remainder: float

    @property
    def interval(self) -> tuple[float, float]:
        center = self.linear + self.quadratic
        radius = self.remainder + _ATOL
        return center - radius, center + radius

    @property
    def sign(self) -> int:
        lo, hi = self.interval
        return 1 if lo > 0 else -1 if hi < 0 else 0


@dataclass(frozen=True)
class Observation:
    tick: int
    target: float
    shifts: tuple[Shift, ...]


def _edge_change(start, offset, size):
    # A pulse-mode input is high for 20 ticks. Equal rise and decay
    # constants make the transmitter linear in the two edge changes.
    added, removed = ((start - 1, start + 19) if offset < 0
                      else (start + 20, start))
    delta = [0.] * size
    x = 0.
    for k in range(min(added, removed), size):
        x += ((k == added) - (k == removed) - x) / 20.
        delta[k] = x
    return delta


def _gate(y, series, gain, alpha, directions):
    """Propagate the constant, two Taylor coefficients and an error bound."""
    x = 0.
    # Per-direction states are the coefficients at the previous tick
    # of this section. The arrays hold upstream values at the current tick.
    states = [(0., 0., 0.)] * len(directions)
    for k, u in enumerate(y):
        z = gain * series[k]
        h = 1. + z
        f = 1. - alpha * h * h
        for i, (delta, linear, quadratic, bounds) in enumerate(directions):
            dx, q, r = states[i]
            d = gain * delta[k]
            t = -2. * alpha * h * d
            v = -alpha * d * d
            # At unit displacement the shifted recurrence propagates the
            # previous residual. The remaining source terms have degrees 3, 4.
            tail = t * q + v * (dx + q) + alpha * d * quadratic[k]
            r = (abs(1. - alpha * (h + d)**2) * r
                 + abs(alpha * (h + d)) * bounds[k] + abs(tail))
            q = f * q + t * dx + v * x + alpha * (h * quadratic[k] + d * (linear[k] + d))
            dx = f * dx + t * x + alpha * (h * (linear[k] + d) + d * (u + z))
            states[i] = dx, q, r
            linear[k], quadratic[k], bounds[k] = dx, q, r
        x = f * x + alpha * h * (u + z)
        y[k] = x


def estimate(layout: region.Layout, center: tuple[int, ...], tick: int, *,
             tip: int | None = None, tip_resistance: int = 86000000,
             middle_contacts: int = 1) -> Observation:
    """Predict four one-tick differences from one nominal input.

    Geometry and optional distal extension follow region._trace. The
    default is a single middle contact. The two distal contacts, if
    present, are at layout.length and tip, with nominal capacitance
    beyond layout.length. Order follows region._packets.
    """
    if (type(layout) is not region.Layout
            or type(layout.middle) not in (int, float)
            or type(layout.distal) not in (int, float)
            or type(tick) is not int or not 0 <= tick <= 30000):
        raise ValueError("invalid branch layout or observation tick")
    region._validate_layout(layout, layout)
    if (type(middle_contacts) is not int or middle_contacts not in (1, 2)
            or (tip is not None and (type(tip) is not int or not layout.length < tip <= 512))
            or type(tip_resistance) is not int or not 8600000 <= tip_resistance <= 86000000
            or (tip is None and tip_resistance != 86000000)):
        raise ValueError("invalid contact configuration")

    packets = region._packets(center)
    shifts = [next((i, b - a) for i, (a, b) in enumerate(zip(center, p)) if a != b)
              for p in packets[1:]]
    size = tick + 1
    series = region.inp.transmitter(region._signal(center)[:size], 20., 20.)
    y = [0.] * size
    directions = [(_edge_change(center[j], s, size), y.copy(), y.copy(), y.copy())
                  for j, s in shifts]
    # Passive sections have a positive, linear response. The very same
    # filter advances all coefficients and the upper bound on the error.
    def passive(alpha, count):
        for row in [y] + [col for _, *cols in directions for col in cols]:
            for _ in range(count):
                x = 0.
                for k, u in enumerate(row):
                    x += alpha * (u - x)
                    row[k] = x

    middle = .2 / (1. + layout.middle)
    distal = .2 / (1. + layout.distal)
    if tip is not None:
        _gate(y, series, 1.e7 / tip_resistance, .2, directions)
        passive(.2, tip - layout.length - 1)
    _gate(y, series, 1.e7 / 86.e6, distal, directions)
    passive(distal, layout.length - layout.site - 1)
    _gate(y, series, middle_contacts * 1.e7 / layout.resistance, middle, directions)
    passive(middle, layout.site - 2)
    _gate(y, series, 1.e7 / 86.e6, .2, directions)
    passive(.2, 1)
    result = tuple(Shift(j, s, -linear[-1], -quadratic[-1], bounds[-1])
                   for (j, s), (_, linear, quadratic, bounds) in zip(shifts, directions))
    if (not 0. <= y[-1] < 1. or any(not all(map(isfinite, r.interval)) for r in result)):
        raise ValueError("invalid sensitivity trajectory")
    return Observation(tick, y[-1], result)
