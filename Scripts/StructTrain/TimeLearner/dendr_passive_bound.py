"""Necessary peak-separation test for a single middle dendritic contact.

The nearest and most distant synapses are fixed at 86 Mohm. The middle
contact and everything between it and the soma are fixed as well. Only
the passive gap between middle and distant contacts can vary. Its response
is causal, nonnegative, common to all packets, and has mass at most one.
The bound does not apply to a changed synapse or an active gap.
"""
from dataclasses import dataclass
from math import fsum

from . import dendr_region_design as region

# Keep the quadratic correlation local. Unrefined ticks retain a valid,
# possibly inconclusive, bound over the full 30,001-sample window.
_MAX_TICK = 1024
_MAX_REFINEMENTS = 256


@dataclass(frozen=True)
class Bound:
    upper: float
    refined: int

    @property
    def excluded(self):
        return self.upper < -region._EPS


@dataclass
class _Path:
    bias: list
    source: list
    near: list
    middle: list


def _path(layout, ticks):
    step = region.cold.step
    alpha = .2 / (1. + layout.middle)
    raw = region.inp.transmitter(region._signal(ticks), 20., 20.)
    near = [x / 86.e6 for x in raw]
    middle = [x / layout.resistance for x in raw]
    zero = [0.] * len(raw)
    source = step._gate(zero, near, .2 / (1. + layout.distal), 1.e7, source=True)
    # With no drive from the distant synapse the downstream gates still
    # respond to the packet. Their additive terms form the intercept.
    y = step._gate(zero, middle, alpha, 1.e7, source=True)
    y = step._smooth(y, alpha, layout.site - 2)
    y = step._gate(y, near, .2, 1.e7, source=True)
    return _Path(step._smooth(y, .2, 1), source, near, middle)


def _reverse(weights, alpha, conductance=None):
    """Transpose one gate in place, keeping transmission within a tick."""
    value = 0.
    for j in reversed(range(len(weights))):
        value += weights[j]
        h = 1. if conductance is None else 1. + 1.e7 * conductance[j]
        weights[j] = value * alpha * h
        value *= 1. - alpha * h * h


def _coefficients(layout, path, tick):
    # The coefficient at lag j is the soma response to a unit delay j
    # applied to the distal source. One adjoint gives all the lags.
    weights = [0.] * tick + [1.]
    alpha = .2 / (1. + layout.middle)
    _reverse(weights, .2)
    _reverse(weights, .2, path.near)
    for _ in range(layout.site - 2):
        _reverse(weights, alpha)
    _reverse(weights, alpha, path.middle)
    return [fsum(a * b for a, b in zip(weights[j:], path.source))
            for j in range(len(weights))]


def _difference(bias, target, foil):
    # Maximize over a subprobability kernel. Zero mass and every unit delay
    # are allowed. Coefficients past either observation time are zero.
    gain = max((x - y for x, y in zip(target, foil)), default=0.)
    return bias + max(0., gain, max(target[len(foil):], default=0.))


def peak_bound(layout, center, anchor):
    """Bound target peak minus the larger peak of two one-tick shifts.

    The second pulse is moved later or the third earlier. A negative bound
    beyond the numerical tolerance excludes a common threshold. All other
    outcomes are inconclusive. The anchor chooses a comparison time only,
    never a restriction on the time of the target maximum.
    """
    if (type(layout) is not region.Layout
            or type(layout.middle) not in (int, float)
            or type(layout.distal) not in (int, float)
            or type(anchor) is not int or not 0 <= anchor <= _MAX_TICK):
        raise ValueError("invalid branch layout or comparison time")
    region._validate_layout(layout, layout)
    packets = region._packets(center)
    target, *foils = [_path(layout, packets[i]) for i in (0, 3, 4)]
    # Nonnegative downstream transfer with row sums <= 1 cannot increase
    # the maximum upstream drive. Each foil is at least its intercept.
    cap = max(target.source)
    floor = max(f.bias[anchor] for f in foils)
    bounds = [x + cap - floor for x in target.bias]
    candidates = [i for i, b in enumerate(bounds) if b >= -region._EPS]
    if not candidates or len(candidates) > _MAX_REFINEMENTS or candidates[-1] > _MAX_TICK:
        return Bound(max(bounds), 0)

    fixed = [_coefficients(layout, f, anchor) for f in foils]
    for count, k in enumerate(candidates, 1):
        a = _coefficients(layout, target, k)
        for f, at_anchor in zip(foils, fixed):
            at_k = at_anchor if k == anchor else _coefficients(layout, f, k)
            for t, b in ((anchor, at_anchor), (k, at_k)):
                bias = target.bias[k] - f.bias[t]
                bounds[k] = min(bounds[k], _difference(bias, a, b))
        if bounds[k] >= -region._EPS:
            break
    return Bound(max(bounds), count)
