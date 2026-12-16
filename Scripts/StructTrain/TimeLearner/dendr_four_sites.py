"""Development fit with four separate dendritic contacts at 20 kHz.

Only the target determines the two middle locations and the channel changes.
The displaced inputs are evaluated once, after both steps, for a diagnostic
threshold. No calibration data or measured responses enter the fit.
"""
from dataclasses import dataclass, replace
from math import fsum, isfinite

from . import dendr_region_design as region


@dataclass(frozen=True)
class Placement:
    ticks: tuple[int, ...]
    initial: region.Layout
    projected: region.Layout
    selected: region.Layout
    tip: int
    anchor: int
    reference: float


@dataclass(frozen=True)
class FourSiteDecision:
    placement: Placement
    peak_tick: int
    isolated_tick: int
    amplitude_error: float
    gap: float
    threshold: float
    joint_peak: float
    prefix_peak: float

    def request(self):
        model = self.placement.selected
        return dict(ticks=list(self.placement.ticks), tip=self.placement.tip, length=model.length,
                    site=model.site, resistance=model.resistance, middle_contacts=1,
                    middle_scale=1. + model.middle, distal_scale=1. + model.distal,
                    threshold=self.threshold)


def _derivatives(layout, tip, signal, tick, solo_tick, reference, params):
    """Back-propagate one voltage sample to the edges of the two pulses.

    Differentiate through the transmitter recurrence as well as the cable.
    Complex arithmetic is used only when differentiating these smooth
    equations. Rounding, extrema and all acceptance checks use real values.
    """
    middle, distal, gain = params
    steps = [.2 / (1. + (middle if 2 <= j <= layout.site else
                         distal if layout.site < j <= layout.length else 0.))
             for j in range(tip + 1)]
    weights = {1: 1.e7 / 86.e6, layout.length: 1.e7 / 86.e6, tip: 1.e7 / 86.e6,
               layout.site: 1.e7 / layout.resistance * (1. + gain)}

    def forward(end, stop, solo):
        sites = {}
        y = [0.] * (stop + 1)
        for j in range(end, -1, -1):
            scale = weights.get(j, 0.) if not solo or j == layout.site else 0.
            alpha = steps[j]
            x = 0.
            terms = []
            for k, upstream in enumerate(y):
                z = signal[k] * scale
                h = 1. + z
                drive = upstream + z - h * x
                if scale and not solo:
                    terms.append((h, alpha * scale * (drive + h * (1. - x))))
                x += alpha * h * drive
                y[k] = x
            if terms:
                sites[j] = terms
        return y[stop], sites

    amplitude, _ = forward(layout.site, solo_tick, True)
    _, sites = forward(tip, tick, False)
    adjoint = [0.] * tick + [1.]
    gradient = [0.] * (tick + 1)
    for j, alpha in enumerate(steps):
        acc = 0.
        for k in range(tick, -1, -1):
            h, slope = sites[j][k] if j in sites else (1., 0.)
            acc += adjoint[k]
            gradient[k] += acc * slope
            adjoint[k] = alpha * h * acc
            acc *= 1. - alpha * h * h
    acc = 0.
    for k in range(tick, -1, -1):
        acc = gradient[k] + .95 * acc
        gradient[k] = acc / 20.
    return gradient, amplitude - reference


def _step(layout, tip, ticks, tick, isolated, reference, origin):
    signal = region.inp.transmitter(region._signal(ticks)[:max(tick, isolated) + 1], 20., 20.)

    def equations(params):
        grad, loss = _derivatives(layout, tip, signal, tick, isolated, reference, params)

        def difference(t):
            early = grad[t + 19] - grad[t - 1]
            late = grad[t] - grad[t + 20]
            return .5 * (early - late)

        return difference(ticks[1]), difference(ticks[2]), loss

    size = 1.e-18
    residual = equations(origin)
    columns = []
    for j in range(3):
        point = list(origin)
        point[j] += size * 1j
        columns.append([x.imag / size for x in equations(point)])
    rows = list(zip(*columns))
    # The isolated third path has no distal sections. Remove the gain
    # constraint using that row before solving for the two capacitances.
    if rows[2][1] != 0. or not rows[2][2] > 0.:
        raise ValueError("unresolved isolated conductance")
    slope = -rows[2][0] / rows[2][2]
    base = -residual[2] / rows[2][2]
    a, b = [(r[0] + r[2] * slope, r[1], -v - r[2] * base)
            for r, v in zip(rows[:2], residual[:2])]
    det = a[0] * b[1] - a[1] * b[0]
    if not abs(det) > 1.e-12:
        raise ValueError("unresolved timing sensitivities")
    cm = (a[2] * b[1] - b[2] * a[1]) / det
    cd = (a[0] * b[2] - b[0] * a[2]) / det
    delta = (cm, cd, base + slope * cm)
    if not all(abs(v + fsum(x * y for x, y in zip(r, delta))) < 1.e-14
               for r, v in zip(rows, residual)):
        raise ValueError("unstable timing correction")
    return tuple(x + y for x, y in zip(origin, delta))


def _layout(start, tip, params, *, move):
    middle, distal, gain = params
    if not all(map(isfinite, params)) or abs(gain) > .02:
        raise ValueError("invalid contact correction")
    length = start.length
    if move:
        # A passive section contributes (4 + 5*distal) ticks of mean
        # delay. Retain the residual after rounding to whole sections.
        delay = (length - start.site) * (4. + 5. * distal)
        count = round(delay / 4.)
        if not 0 < count < tip - start.site:
            raise ValueError("separate contact outside the cable")
        length = start.site + count
        distal = (delay / count - 4.) / 5.
    dest = region.Layout(length, start.site, round(start.resistance / (1. + gain)),
                         middle, distal)
    region._validate_layout(dest, replace(start, length=length))
    return dest


def _run(task):
    layout, tip, ticks, isolated = task
    y, = region._trace((layout, ticks, isolated, False),
                       tip=None if isolated else tip, middle_contacts=1)
    return y


def _peaks(rows, anchor, last):
    target, solo = rows
    tick = target.index(max(target))
    if not last <= tick <= anchor + 2 or abs(tick - anchor) > 2:
        raise ValueError("unresolved total peak")
    return tick, region.cold._third_peak(solo, anchor)


def _shifted_peak(y, tick, old_tick, anchor, reference):
    """Distinguish a changed maximizing sample from an amplitude miss."""
    if abs(y[tick] - reference) <= region._AMP:
        region._check_path(y, tick, anchor, reference)
        return False
    if (tick == old_tick or abs(old_tick - anchor) > 2
            or not abs(y[old_tick] - reference) <= region._AMP):
        raise ValueError("projected amplitude outside tolerance")
    # Keep the original isolation and time bounds for the actual peak.
    # This is an intermediate step, not the final amplitude check.
    if (abs(tick - anchor) > 2 or not y[tick] - max(
            y[i] for i in range(anchor - 3, anchor + 4) if i != tick) > region._EPS):
        raise ValueError("unresolved shifted maximum")
    return True


def _match_envelope(start, model, ticks, anchor, reference):
    """One gain adjustment at fixed capacities, based only on the target.

    For positive slopes every sample supplies an upper bound on the gain
    change. At the smallest such bound the largest linearized sample equals
    the reference, even if a different sample becomes the maximum.
    """
    signal = region.inp.transmitter(region._signal(ticks)[:anchor + 4], 20., 20.)
    g = [value / model.resistance for value in signal]
    y, slopes = region.cold.amplitude.sensitivity(
        g, model.site, 1., middle_scale=1. + model.middle)
    band = range(anchor - 3, anchor + 4)
    if not all(isfinite(y[i]) and isfinite(slopes[i]) and slopes[i] > 0. for i in band):
        raise ValueError("unresolved amplitude sensitivity")
    if abs(max(y[i] for i in band) - reference) <= region._AMP:
        return model
    change = min((reference - y[i]) / slopes[i] for i in band)
    if not isfinite(change) or change <= -1.:
        raise ValueError("invalid envelope correction")
    dest = replace(model, resistance=round(model.resistance / (1. + change)))
    region._validate_layout(dest, start)
    actual = model.resistance / dest.resistance - 1.
    predicted = [v + actual * d for v, d in zip(y, slopes)]
    peak = max(band, key=predicted.__getitem__)
    region._check_path(predicted, peak, anchor, reference)
    return dest


def place(initial, ticks, *, map_tasks=map) -> Placement:
    """Choose one discrete location and refine once at the predicted peak."""
    return _place(initial, ticks, region._prepare(initial, ticks)[1], map_tasks)


def _place(initial, ticks, design, map_tasks):
    if (design['status'] != 'check' or type(design.get('count')) is not int
            or design['count'] != 1):
        raise ValueError("single middle contact required")
    _, kinetics = region.cold._initial_parameters(initial, 20000)
    if kinetics != (20., 20., 1.):
        raise ValueError("unsupported synaptic kinetics")
    anchor = design['anchor']
    isolated = design['third']['tick']
    reference = design['references'][2]['value']
    length = 1 + round((anchor - design['references'][1]['tick']) / 4.)
    tip = design['parameters'][0]['length']
    start = region.Layout(length, design['middle'], design['resistance'])
    region._validate_layout(start, start)
    if not length < tip <= 512 or abs(isolated - anchor) > 2 or anchor < ticks[-1]:
        raise ValueError("unresolved baseline")
    params = _step(start, tip, ticks, anchor, isolated, reference, (0., 0., 0.))
    projected = _layout(start, tip, params, move=True)
    rows = list(map_tasks(_run, [(projected, tip, ticks, solo) for solo in (False, True)]))
    tick, k = _peaks(rows, anchor, ticks[-1])
    shifted = _shifted_peak(rows[1], k, isolated, anchor, reference)
    origin = (projected.middle, projected.distal, start.resistance / projected.resistance - 1.)
    fixed = replace(start, length=projected.length)
    params = _step(fixed, tip, ticks, tick, k, reference, origin)
    selected = _layout(fixed, tip, params, move=False)
    if shifted:
        selected = _match_envelope(fixed, selected, ticks, anchor, reference)
    return Placement(ticks, start, projected, selected, tip, anchor, reference)


def propose(initial, ticks, *, map_tasks=map) -> FourSiteDecision:
    """Validate a fixed proposal against four shifts and two separate controls."""
    return _evaluate(place(initial, ticks, map_tasks=map_tasks), map_tasks)


def _evaluate(plan, map_tasks):
    ticks = plan.ticks
    packets = region._packets(ticks)
    joint = (ticks[0], ticks[1] + 1, ticks[2] + 1, ticks[3])
    prefix = region._prefix_probe(ticks)
    if any(b - a < 40 for seq in (*packets, joint) for a, b in zip(seq, seq[1:])):
        raise ValueError("unresolved control interval")
    tasks = [(plan.selected, plan.tip, seq, False) for seq in (*packets, joint, prefix)]
    tasks.append((plan.selected, plan.tip, ticks, True))
    rows = list(map_tasks(_run, tasks))
    tick, k = _peaks((rows[0], rows[-1]), plan.anchor, ticks[-1])
    error = region._check_path(rows[-1], k, plan.anchor, plan.reference)
    gap, level = region._threshold(rows[:5], tick, ticks[-1])
    joint_peak, prefix_peak = max(rows[5]), max(rows[6])
    if not max(joint_peak, prefix_peak) < level - 4.e-10:
        raise ValueError("additional control reaches the diagnostic threshold")
    return FourSiteDecision(plan, tick, k, error, gap, level, joint_peak, prefix_peak)
