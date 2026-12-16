"""Outward enclosures of the pre-spike 20 kHz shared-branch recurrence.

One fixed contact on section 1 and one on the last section (86 Mohm),
two equal middle contacts, passive soma, nominal section capacitance 25 pF.
The box is a relaxation: even independent changes at each tick are allowed.
A negative separation bound rules out this branch within the specified box.
An overlapping enclosure does not establish feasibility.
"""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Enclosure:
    lower: tuple[int, ...]
    upper: tuple[int, ...]
    scale: int
    tail_upper: int

    def maximum(self):
        """Bounds on the maximum over the trace and the remaining silent tail."""
        return (Fraction(max(self.lower), self.scale),
                Fraction(max(max(self.upper), self.tail_upper), self.scale))


def _divide(x, y, upper):
    return -((-x) // y) if upper else x // y


def _side(ticks, end, size, site, resistance, radii, scale, upper):
    sign = 1 if upper else -1
    pulse = [0] * (end + 1)
    for k in ticks:
        pulse[k:k + 20] = [scale] * 20
    h = 0
    for k, s in enumerate(pulse):
        h = _divide(19 * h + s, 20, upper)
        pulse[k] = h
    current = [0] * len(pulse)
    last = 0
    for j in range(size, -1, -1):
        radius = radii[1] if j > site else radii[0] if j > 1 else 0
        if j == site:
            num, den = 20000000 * (100 + sign * radii[2]), resistance * 100
        elif j in (1, size):
            num, den = 5, 43
        else:
            num, den = 0, 1
        x = 0
        for k, upstream in enumerate(current):
            z = _divide(num * pulse[k], den, upper)
            h = scale + z
            # x' = x + alpha*(1+z)*(upstream+z-(1+z)*x).
            # Monotone in x for alpha*(1+z)^2 <= 1, and in z for
            # x <= 1/2, since upstream+1+2*z-2*(1+z)*x >= 0.
            delta = 20 * h * (scale * (upstream + z) - h * x)
            cap = 100 - radius if sign * delta > 0 else 100 + radius
            x += _divide(delta, cap * scale * scale, upper)
            if not 0 <= 2 * x <= scale:
                raise ArithmeticError("outside the monotonicity interval")
            current[k] = x
        last = max(x, last)
    # With no new input the transmitter decays as .95^k. For a common
    # cap on all compartments each loaded update can raise that cap by
    # at most alpha*(1+z)*z. The three coefficients sum to less than
    # one times the transmitter level. Its remaining sum is 19*h_end.
    return tuple(current), last + 20 * pulse[-1]


def enclose(ticks, end, *, size, site, resistance, radii=(2, 4, 2), digits=18):
    """Integer tick starts, inclusive end and nominal middle resistance in ohms.

    radii are integer percentage tolerances for middle and distal section
    capacitances and common middle conductance, respectively. All endpoints
    are stored in units of 10**(-digits). Supports a complete pulse train.
    """
    if (type(ticks) is not tuple or not ticks or type(radii) is not tuple
            or len(radii) != 3 or any(type(x) is not int for x in
                                     (*ticks, end, size, site, resistance, *radii, digits))
            or not 1 < site < size <= 512 or resistance <= 0
            or not 12 <= digits <= 30 or not 0 <= ticks[0]
            or any(b - a < 20 for a, b in zip(ticks, ticks[1:]))
            or not ticks[-1] + 19 <= end <= 30000
            or not all(0 <= p <= 10 for p in radii)):
        raise ValueError("invalid branch, bounds or incomplete pulse train")
    # Keep z <= .3 even after rounding, alpha <= 2/9. This also ensures
    # that the total coefficient used in the tail bound is below one.
    if 20000000 * (100 + radii[2]) > 30 * resistance:
        raise ValueError("middle contact gain outside the proved range")
    scale = 10 ** digits
    args = ticks, end, size, site, resistance, radii, scale
    lower, _ = _side(*args, False)
    upper, tail = _side(*args, True)
    if any(a > b for a, b in zip(lower, upper)):
        raise ArithmeticError("inverted enclosure")
    return Enclosure(lower, upper, scale, tail)
