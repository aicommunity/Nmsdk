"""Fixed-length development design for a single contact on input three.

All four comparison packets come from the supplied centre. This result
must not be passed to a native builder expecting a pair of middle contacts.
"""
from dataclasses import dataclass, replace
from functools import partial
from math import isfinite

from . import dendr_region_design as region


@dataclass(frozen=True)
class SingleContact:
    initial: region.Layout
    selected: region.Layout
    isolated_tick: int
    peak_tick: int
    amplitude_error: float
    gap: float
    threshold: float
    linear_gap: float
    amplitude_adjusted: bool


def _correct(start, layout, rows, gradients, tick, isolated, anchor, reference, last):
    """Use one nominal gain derivative, then check every predicted margin."""
    slope = gradients[5][3][isolated]
    if not isfinite(slope) or slope <= 0.:
        raise ValueError("unresolved single-contact gain derivative")
    # Gain is measured relative to the original conductance, even after
    # rounding the resistance of the two-region solution to whole ohms.
    gain = start.resistance / layout.resistance
    target = gain + (reference - rows[5][isolated]) / slope
    if not isfinite(target) or target <= 0.:
        raise ValueError("invalid single-contact gain")
    selected = replace(layout, resistance=round(start.resistance / target))
    region._validate_layout(selected, start)
    change = start.resistance / selected.resistance - gain
    predicted = [[v + change * g for v, g in zip(y, gradient[3])]
                 for y, gradient in zip(rows, gradients)]
    region._check_path(predicted[5], isolated, anchor, reference)
    region._threshold(predicted[:5], tick, last)
    return selected


def _required_middle(rows, tick, isolated, anchor):
    """Lower bound on the fractional capacitance increase at the original site.

    Compare the target and a late third input at the target peak. Even if
    every other parameter takes its most favourable allowed value, this
    particular pair must be separated before a threshold can exist.
    """
    if tick != anchor or isolated != anchor - 2:
        return None
    target, late = rows[0], rows[2]
    if late[0][tick] != max(late[0]) or any(
            max(other[0]) >= late[0][tick] for other in (rows[1], rows[3], rows[4])):
        return None
    gap, slope, distal, gain = (a[tick] - b[tick] for a, b in zip(target, late))
    if slope <= 0. or gap >= 0.:
        return None
    required = (region._EPS - gap - .04 * abs(distal) - .02 * abs(gain)) / slope
    return required if required > .02 else None


def _opposed_late_shifts(rows, tick, isolated, anchor):
    """Certify that two late inputs block the original target peak.

    At the later peak of the late third input and the original peak of
    the late second input the distal derivatives have opposite signs.
    A convex combination cancels the distal term. Even if conductance
    and both capacitances vary independently, a negative upper bound
    excludes positive separation at this tick in the linear model.
    """
    if tick != anchor or isolated != anchor + 1:
        return False
    target = rows[0]
    peak = target[0][tick]
    if any(peak - max(rows[j][0]) <= region._EPS for j in (1, 4)):
        return False

    def contrast(index, at):
        other = rows[index]
        if other[0][at] != max(other[0]) or other[0][at] <= peak:
            return None
        return tuple(a[tick] - b[at] for a, b in zip(target, other))

    third = contrast(2, tick + 1)
    second = contrast(3, tick)
    if not third or not second or not third[2] < 0. < second[2]:
        return False
    weight = second[2] / (second[2] - third[2])
    gap, middle, distal, gain = (weight * a + (1. - weight) * b
                                 for a, b in zip(third, second))
    upper = gap + .02 * abs(middle) + .04 * abs(distal) + .02 * abs(gain)
    return upper < -region._EPS


def _next_site(start, required):
    # A passive section changes its mean delay from 4 to 4 + 5m ticks.
    # This is an initial estimate only. The synaptic site is also re-evaluated.
    site = start.site + 1
    middle = ((site - 2) * (4. + 5. * required) / (site - 1) - 4.) / 5.
    if site >= start.length or not abs(middle) <= .02:
        raise ValueError("one section cannot recover the delay within bounds")
    return site, middle


def _new_layout(start, required, ticks, anchor, reference):
    site, middle = _next_site(start, required)
    x = region.inp.transmitter(region._signal(ticks), 20., 20.)
    g = [a / 86.e6 for a in x[:anchor + 4]]
    scale = 1.
    for _ in range(4):
        y, dy = region.cold.amplitude.sensitivity(g, site, scale, middle_scale=1. + middle)
        k = max(range(anchor - 2, anchor + 3), key=y.__getitem__)
        if not y[k] > max(y[k-1], y[k+1]) or not dy[k] > 0.:
            raise ValueError("unresolved amplitude at the next middle site")
        if abs(y[k] - reference) <= region._AMP * .1:
            return region.Layout(start.length, site, round(86.e6 / scale), middle=middle)
        scale += (reference - y[k]) / dy[k]
        if not 1. < scale <= 10.:
            raise ValueError("initial conductance outside contact bounds")
    raise ValueError("amplitude not resolved after moving the contact")


def _directed_step(rows, start, anchor, reference):
    """Move both peak times once, only for the residual late-third error."""
    tick = rows[0][0].index(max(rows[0][0]))
    k = region.cold._third_peak(rows[5][0], anchor)
    region._check_path(rows[5][0], k, anchor, reference)
    if tick != anchor or k != anchor + 1 or rows[5][3][k] <= 0.:
        raise ValueError("unsupported peak times at the new site")
    shifted_tick = rows[2][0].index(max(rows[2][0]))
    margins = [rows[0][0][tick] - max(row[0]) for row in rows[1:5]]
    if (margins[1] >= 0. or min(margins[0], *margins[2:]) <= region._EPS
            or shifted_tick != tick + 1):
        raise ValueError("late third input is not the sole limiting shift")
    # Check that added delay reduces the deficit at the original peak.
    # The new threshold must also withstand the later maximum of the foil.
    ratio = -rows[5][1][k] / rows[5][3][k]
    slope = (rows[0][1][tick] - rows[2][1][tick]
             + ratio * (rows[0][3][tick] - rows[2][3][tick]))
    if not slope > 0.:
        raise ValueError("delay correction would not improve separation")
    limits = (-.02 - start.middle, .02 - start.middle, .04, -.02, .02)
    point, linear, isolated, _ = region._two_regions(
        rows, anchor, shifted_tick, k + 1, reference, limits=limits)
    return point, linear, isolated, shifted_tick


def propose(initial, ticks, *, map_tasks=map) -> SingleContact:
    """One bounded regional fit with at most one amplitude correction."""
    return _fit_single(initial, ticks, region._prepare(initial, ticks), map_tasks=map_tasks)


def _fit_single(initial, ticks, prepared, *, map_tasks, automatic=False):
    packets, design, nominal = prepared
    if design['status'] != 'check' or design['count'] != 1:
        raise ValueError("one middle contact and an admitted initial design required")
    _, kinetics = region.cold._initial_parameters(initial, 20000)
    if kinetics != (20., 20., 1.):
        raise ValueError("unsupported synaptic kinetics")
    start = region.Layout(design['parameters'][0]['length'], design['middle'],
                          design['resistance'])

    def run(layout, gradients):
        region._validate_layout(layout, start)
        tasks = [(layout, packet, False, gradients) for packet in packets]
        tasks.append((layout, ticks, True, gradients))
        return list(map_tasks(partial(region._trace, middle_contacts=1), tasks))

    rows = run(start, True)
    y = rows[0][0]
    if len(y) != len(nominal) or max(abs(a - b) for a, b in zip(y, nominal)) > region._EPS / 2:
        raise ValueError("initial response mismatch")
    tick = y.index(max(y))
    anchor, isolated = design['anchor'], design['third']['tick']
    reference = design['references'][2]['value']
    region._check_path(rows[5][0], isolated, anchor, reference)
    required = _required_middle(rows, tick, isolated, anchor) if automatic else None
    if automatic and _opposed_late_shifts(rows, tick, isolated, anchor):
        tick += 1
        limits = (-.02, .02, .04, -.02, .02)
        point, linear, isolated, _ = region._two_regions(
            rows, anchor, tick, isolated + 1, reference, limits=limits)
    elif required is None:
        point, linear, isolated, _ = region._two_regions(rows, anchor, tick, isolated, reference)
    else:
        start = _new_layout(start, required, ticks, anchor, reference)
        rows = run(start, True)
        point, linear, isolated, tick = _directed_step(rows, start, anchor, reference)
    middle, distal, gain = point
    selected = replace(start, middle=start.middle + middle, distal=distal,
                       resistance=round(start.resistance / (1. + gain)))
    finite = [r[0] for r in run(selected, False)]
    adjusted = abs(finite[5][isolated] - reference) > region._AMP
    if adjusted:
        selected = _correct(start, selected, finite, rows, tick, isolated,
                            anchor, reference, ticks[-1])
        finite = [r[0] for r in run(selected, False)]
    error = region._check_path(finite[5], isolated, anchor, reference)
    gap, level = region._threshold(finite[:5], tick, ticks[-1])
    return SingleContact(start, selected, isolated, tick, error, gap, level, linear, adjusted)
