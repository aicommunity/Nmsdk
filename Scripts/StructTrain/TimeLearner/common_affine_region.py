"""Two-parameter feasibility checks on recorded affine constraints.

These checks are exact for the supplied numbers (including the binary
values of floats), not for the underlying nonlinear neuron equations.
Use closed half-planes for bounds. Strict switching inequalities must
also be checked at the actual candidate, after rounding its parameters.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite


def _scalar(value):
    if type(value) not in (int, float, Fraction) or (
            type(value) is float and not isfinite(value)):
        raise ValueError("finite real coefficient required")
    return value if type(value) is Fraction else Fraction(value)


@dataclass(frozen=True)
class Affine:
    """The function constant + dx*x + dy*y."""

    constant: Fraction
    dx: Fraction
    dy: Fraction

    def __post_init__(self):
        for name in ("constant", "dx", "dy"):
            object.__setattr__(self, name, _scalar(getattr(self, name)))

    def at(self, point):
        x, y = point
        return self.constant + self.dx * _scalar(x) + self.dy * _scalar(y)

    def __neg__(self):
        return Affine(-self.constant, -self.dx, -self.dy)


@dataclass(frozen=True)
class Region:
    """Start from box() and progressively intersect with affine constraints."""

    vertices: tuple[tuple[Fraction, Fraction], ...]

    @classmethod
    def box(cls, xmin, xmax, ymin, ymax):
        a, b, c, d = map(_scalar, (xmin, xmax, ymin, ymax))
        if a > b or c > d:
            raise ValueError("reversed parameter interval")
        return cls(tuple(dict.fromkeys(((a, c), (b, c), (b, d), (a, d)))))

    def restrict(self, form: Affine, lower=0):
        """Keep points with form(x,y) >= lower, including isolated contacts."""
        level = _scalar(lower)
        vs = self.vertices
        values = [form.at(p) - level for p in vs]
        if all(v >= 0 for v in values):
            return self
        out = []
        for i, end in enumerate(vs):
            a, b = values[i - 1], values[i]
            if a < 0 < b or b < 0 < a:
                ratio = a / (a - b)
                out.append(tuple(x + ratio * (y - x) for x, y in zip(vs[i - 1], end)))
            if b >= 0:
                out.append(end)
        return Region(tuple(dict.fromkeys(out)))

    def span(self, form: Affine):
        if not self.vertices:
            raise ValueError("empty feasible region")
        values = [form.at(p) for p in self.vertices]
        return min(values), max(values)

    def interior(self):
        """A strict interior point, or None for an empty or flat region."""
        vs = self.vertices
        if len(vs) < 3 or not sum(vs[i-1][0]*p[1] - vs[i-1][1]*p[0]
                                  for i, p in enumerate(vs)):
            return None
        return tuple(sum(axis, Fraction()) / len(vs) for axis in zip(*vs))
