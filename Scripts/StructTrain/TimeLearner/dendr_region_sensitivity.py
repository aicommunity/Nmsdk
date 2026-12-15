"""Timing sensitivity of the shared distal interval of a 25 pF branch.

All channels in (middle, length] use C/C0 = scale. The excitatory
recurrence is sufficient here only for the unidirectional, nonspiking
branch with the inhibitory channels at rest. No native model is edited.
"""
from math import isfinite

from . import dendr_shared_step as step
from .native_evidence import require


def _section(values, derivatives, conductance, scale):
    """Propagate the signal and its derivative with respect to C/C0."""
    alpha = .2 / scale
    y, dy = [], []
    u = du = 0.
    for i, (v, dv) in enumerate(zip(values, derivatives)):
        z = 0. if conductance is None else 1.e7 * conductance[i]
        a = 1. + z
        require(z >= 0. and alpha*a*a <= 1., 'region_nonmonotone')
        delta = alpha*a*(v + z - a*u)
        # alpha' = -alpha/scale. The upstream input is from this tick.
        du += alpha*a*(dv - a*du) - delta/scale
        u += delta
        y.append(u)
        dy.append(du)
    return y, dy


def response(groups, length, middle, scale=1.):
    """Return voltage and dV/dscale, including propagation to the soma.

    The first two inputs occupy one physical contact at length. The
    group's distal conductance occurs once. The middle contact is outside
    the modified region, even for consecutive attachment positions.
    """
    require(type(length) is int and type(middle) is int and
            1 < middle < length <= 512, 'region_geometry')
    require(type(scale) in (float, int) and isfinite(scale) and
            .98 <= scale <= 1.02, 'region_scale')
    require(len(groups) == 3 and len(groups[0]) > 0, 'region_inputs')
    n = len(groups[0])
    for g in groups:
        step._vector(g, n)
    x, dx = _section([0.]*n, [0.]*n, groups[0], scale)
    for _ in range(length-middle-1):
        x, dx = _section(x, dx, None, scale)
    for g, count in ((groups[1], middle-2), (groups[2], 1)):
        x = step._gate(x, g, .2, 1.e7, source=True)
        dx = step._gate(dx, g, .2, 1.e7)
        x = step._smooth(x, .2, count)
        dx = step._smooth(dx, .2, count)
    require(min(x) >= 0. and max(x) < 100. and all(isfinite(d) for d in dx),
            'region_invalid_signal')
    return x, dx


def balance(rows, split, peak):
    """One linearized step for earlier, target, later (voltage, slope) pairs.

    Require unique late peaks before and after projection. This diagnostic
    does not establish a finite improvement, a threshold, or convergence.
    """
    require(len(rows) == 3 and all(len(r) == 2 for r in rows), 'region_rows')
    n = len(rows[0][0])
    require(type(split) is int and type(peak) is int and
            0 < split < peak < n-1, 'region_peak')
    for y, dy in rows:
        step._vector(y, n)
        step._vector(dy, n)
        require(y[peak] > max(max(y[:peak]), max(y[peak+1:])) + 4.e-10,
                'region_unresolved_peak')
    (a, da), _, (b, db) = rows
    denominator = da[peak] - db[peak]
    require(abs(denominator) > 8.e-10, 'region_flat_contrast')
    change = (b[peak]-a[peak])/denominator
    require(isfinite(change) and abs(change) <= .02, 'region_step_limit')
    forecast = [[u + change*d for u, d in zip(y, dy)] for y, dy in rows]
    for v in forecast:
        step._vector(v, n)
        require(v[peak] > max(max(v[:peak]), max(v[peak+1:])) + 4.e-10,
                'region_peak_moved')
    target = forecast[1][peak]
    near = target - max(forecast[0][peak], forecast[2][peak])
    early = target - max(max(v[:split]) for v in forecast)
    require(min(near, early) > 8.e-10, 'region_nonpositive_margin')
    return dict(scale=1.+change, near_margin=near, early_margin=early, tick=peak)
