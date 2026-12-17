"""Bounded development proposal for a four-input, 20 kHz shared branch.

Start with an untrained one-section model. All comparator pulses are
derived from the supplied packet, never from recorded receiver outputs.
One inward projection precedes a distal-only or a two-region correction.
A finite check is obligatory. This is not a training certificate.
"""
from dataclasses import dataclass, replace
from functools import partial
from math import floor, fsum, isfinite

from . import dendr_cold_design as cold
from . import dendr_input_prediction as inp
from .dendr_amplitude_step import middle_step
from .dendr_distal_balance import Response, balance
from .dendr_position_projection import project

_EPS = 8.e-10
_AMP = 1.e-5


@dataclass(frozen=True)
class Layout:
    length: int
    site: int
    resistance: int
    middle: float = 0.
    distal: float = 0.


@dataclass(frozen=True)
class Decision:
    initial: Layout
    selected: Layout
    mode: str
    isolated_tick: int
    peak_tick: int
    amplitude_error: float
    gap: float
    threshold: float
    linear_gap: float
    retained_peak_bound: float | None


def _validate_layout(model, start):
    if (type(model.site) is not int or type(model.length) is not int
            or not 1 < model.site == start.site < model.length <= 512
            or not 0 <= start.length - model.length <= 8
            or type(model.resistance) is not int
            or not 8600000 <= model.resistance <= 86000000
            or abs(start.resistance / model.resistance - 1.) > .02
            or not abs(model.middle) <= .02 or not abs(model.distal) <= .04):
        raise ValueError("outside branch correction bounds")


def _packets(center):
    if (type(center) is not tuple or len(center) != 4
            or any(type(t) is not int for t in center)
            or center[0] != 20 or center[3] != 520
            or any(b - a <= 21 for a, b in zip(center, center[1:]))):
        raise ValueError("resolved four-pulse development input required")
    _, b, c, _ = center
    return (center, (20, b - 1, c, 520), (20, b, c + 1, 520),
            (20, b + 1, c, 520), (20, b, c - 1, 520))


def _signal(ticks):
    y = [0.] * 30001
    for t in ticks:
        y[t:t + 20] = [1.] * 20
    return y


def _inward_delta(last_passive, source, site, resistance):
    """Exact response increment for removing one distal passive section.

    For the nominal passive recurrence z[k] = .8*z[k-1] + .2*u[k],
    bypassing it adds u[k]-z[k] = 4*(z[k]-z[k-1]) to the middle input.
    All remaining conductances depend on the stimulus alone. Propagate
    only the difference, including the time-dependent loads of the
    middle and near contacts. This is a finite step, not a derivative
    of the eventual maximum. Its tick must be selected again.
    """
    previous = 0.
    delta = []
    for value in last_passive:
        delta.append(4. * (value - previous))
        previous = value
    for j in range(site, -1, -1):
        x = 0.
        if j == site or j == 1:
            gain = 2.e7 / resistance if j == site else 1.e7 / 86.e6
            for k, upstream in enumerate(delta):
                h = 1. + gain * source[k]
                x += .2 * h * (upstream - h * x)
                delta[k] = x
        else:
            for k, upstream in enumerate(delta):
                x += .2 * (upstream - x)
                delta[k] = x
    return delta


def _trace(task, *, tip=None, tip_resistance=86000000, tip_derivatives=False,
           shared=False, middle_contacts=2, with_inward=False):
    """Finite projection, optionally with derivatives at the supplied layout.

    The gradients are taken with respect to the two fractional capacitance
    changes and the common fractional gain of the middle contacts.
    Instead, tip_derivatives returns the first and second derivatives
    with respect to the fractional gain of the last contact. In shared mode
    the two distal input labels refer to a single physical synapse.
    With with_inward=True, return (original, inward_increment) for the
    unmodified two-contact initial layout. No alternate layout is built.
    """
    model, ticks, isolated, gradients = task
    m, length = model.site, model.length
    if type(with_inward) is not bool:
        raise ValueError("with_inward must be boolean")
    if with_inward:
        if (isolated or gradients or shared or tip is not None or middle_contacts != 2
                or model.middle != 0. or model.distal != 0.):
            raise ValueError("nominal unextended middle pair required")
        _validate_layout(model, model)
        if length - m < 2:
            raise ValueError("no removable passive section")
    if type(middle_contacts) is not int or middle_contacts not in (1, 2):
        raise ValueError("one or two middle contacts required")
    if type(shared) is not bool or (shared and (tip is not None or isolated)):
        raise ValueError("shared distal contact requires the original full branch")
    if tip is not None and (type(tip) is not int or not length < tip <= 512):
        raise ValueError("invalid extended contact")
    if shared:
        tip = length
    if (type(tip_resistance) is not int or not 8600000 <= tip_resistance <= 86000000
            or type(tip_derivatives) is not bool
            or (tip is None and (tip_derivatives or tip_resistance != 86000000))
            or (tip_derivatives and (gradients or isolated))):
        raise ValueError("invalid tip parameters")
    end = length if tip is None else tip
    source = inp.transmitter(_signal(ticks), 20., 20.)
    y = [0.] * len(source)
    count = 3 if gradients else 2 if tip_derivatives else 0
    slopes = [[0.] * len(source) for _ in range(count)]
    for j in range(m if isolated else end, -1, -1):
        if with_inward and j == m:
            increment = _inward_delta(y, source, m, model.resistance)
        scale = 1. + (model.distal if m < j <= length else model.middle if 2 <= j <= m else 0.)
        alpha = .2 / scale
        multiplier = (middle_contacts * 1.e7 / model.resistance if j == m else
                      1.e7 / tip_resistance if j == tip else
                      1.e7 / 86.e6 if not isolated and j in (1, length) else 0.)
        x = 0.
        deriv = [0., 0., 0.]
        region = 1 if m < j <= length else 0 if 2 <= j <= m else -1
        for k, upstream in enumerate(y):
            z = multiplier * source[k]
            h = 1. + z
            drive = upstream + z - h * x
            change = alpha * h * drive
            if gradients:
                for index, col in enumerate(slopes):
                    deriv[index] += alpha * h * (col[k] - h * deriv[index])
                    if index == region:
                        deriv[index] -= change / scale
                    if index == 2 and j == m:
                        deriv[index] += alpha * z * (drive + h * (1. - x))
                    col[k] = deriv[index]
            elif tip_derivatives:
                # The second derivative uses the first from the previous tick.
                deriv[1] += alpha * h * (slopes[1][k] - h * deriv[1])
                if j == tip:
                    deriv[1] += 2. * alpha * z * (z * (1. - x) - 2. * h * deriv[0])
                deriv[0] += alpha * h * (slopes[0][k] - h * deriv[0])
                if j == tip:
                    deriv[0] += alpha * z * (drive + h * (1. - x))
                slopes[0][k], slopes[1][k] = deriv[0], deriv[1]
            x += change
            y[k] = x
    if not all(0. <= v < 1. for v in y) or any(not isfinite(v) for col in slopes for v in col):
        raise ValueError("invalid branch trajectory")
    if with_inward:
        if not all(isfinite(x) for x in increment):
            raise ValueError("invalid inward increment")
        return y, increment
    return (y, *slopes)


def _position(start, gaps, one_step, measure, *, resolve_conflict=False):
    """Retain the single-region rule when all limiting shifts fit its budget.

    If both early shifts improve but the third pulse would need more than
    eight sections, use the second to select the length. Optionally keep
    the initial length when two different pulses require opposing changes.
    """
    limiting = tuple(i for i, g in enumerate(gaps) if g <= _EPS)
    if not limiting:
        raise ValueError("no correction required")
    first = one_step(start.length - 1, limiting)
    if len(first) != len(limiting) or not all(-1. < v < 1. for v in first):
        raise ValueError("invalid neighbouring responses")
    if resolve_conflict and len(limiting) == 2 and limiting[0] % 2 != limiting[1] % 2:
        # _packets alternates inputs two and three. Each slope subtracts
        # two gaps, each already subject to a two-peak uncertainty.
        slopes = [value - gaps[i] for i, value in zip(limiting, first)]
        if min(slopes) < -2. * _EPS and max(slopes) > 2. * _EPS:
            return start.length, True
    if limiting == (0, 3):
        a, b = (y - gaps[i] for i, y in zip(limiting, first))
        if a > 0. and b > 0. and gaps[3] + 8 * b <= _EPS:
            distance = (_EPS - gaps[0]) / a
            if not distance < 8.:
                raise ValueError("second pulse exceeds spatial budget")
            position = start.length - (floor(distance) + 1)
            if position <= start.site or measure(position, (0,))[0] <= _EPS:
                raise ValueError("second pulse failed spatial check")
            return position, True

    def request(length, indices):
        if length == start.length - 1 and indices == limiting:
            return first
        return measure(length, indices)

    return project(start.length, start.site, gaps, request).length, False


def _clip(planes, level, left, right, radius=.04):
    polygon = [(left, -radius), (right, -radius), (right, radius), (left, radius)]
    for base, u, v in planes:
        cut = []
        for p, q in zip(polygon, polygon[1:] + polygon[:1]):
            x = base + u * p[0] + v * p[1] - level
            y = base + u * q[0] + v * q[1] - level
            if x >= 0.:
                cut.append(p)
            if (x >= 0.) != (y >= 0.):
                t = x / (x - y)
                cut.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        polygon = cut
        if not polygon:
            break
    return polygon


def _two_regions(rows, anchor, tick, isolated_tick, reference, *, limits=None):
    """Maximise the least linearised gap under the local peak constraints.

    Eliminate conductance using the required isolated amplitude. First try
    to preserve its tick and amplitude. Only a certified nonpositive upper
    bound permits moving this peak to the total peak within the time band.
    """
    y, dm, dd, dg = rows[0]
    sy, sm, sd, sg = rows[5]
    if abs(tick - anchor) > 2 or any(sd):
        raise ValueError("isolated path cannot be aligned")
    retained = None
    local = limits is not None
    left_limit, right_limit, radius, gain_low, gain_high = (
        limits if local else (-.02, .02, .04, -.02, .02))

    def solve(k, offset):
        if sg[k] <= 0.:
            raise ValueError("nonpositive isolated gain derivative")
        ratio = -sm[k] / sg[k]
        if ratio <= 0.:
            raise ValueError("unsupported middle derivative")
        left = max(left_limit, (gain_low - offset) / ratio)
        right = min(right_limit, (gain_high - offset) / ratio)
        for i in range(anchor - 3, anchor + 4):
            if i == k:
                continue
            h = sy[k] - sy[i] + offset * (sg[k] - sg[i]) - _EPS
            slope = sm[k] - sm[i] + ratio * (sg[k] - sg[i])
            if slope > 0.:
                left = max(left, -h / slope)
            elif slope < 0.:
                right = min(right, -h / slope)
            elif h < 0.:
                raise ValueError("ambiguous isolated peak")
        if not left < right:
            raise ValueError("no admissible middle capacitance")

        def planes():
            top = y[tick] + offset * dg[tick]
            slope = dm[tick] + ratio * dg[tick]
            for j, (v, b, c, g) in enumerate(rows[:5]):
                for i, current in enumerate(v):
                    if j == 0 and i == tick:
                        continue
                    yield (top - (current + offset * g[i]),
                           slope - (b[i] + ratio * g[i]), dd[tick] - c[i])

        # Bound each plane on the whole rectangle. Exclude only those
        # whose minimum exceeds an upper bound on the optimum.
        upper = min(a + max(left * b, right * b) + radius * abs(c)
                    for a, b, c in planes())
        if upper <= _EPS:
            return upper, None
        active = [(a, b, c) for a, b, c in planes()
                  if a + min(left * b, right * b) - radius * abs(c) <= upper + 2.e-12]
        if not active or len(active) > 500:
            raise ValueError("unsupported number of limiting constraints")
        # Bisection of the feasible margin, without further model evaluations.
        low = min(a for a, _, _ in active) - 1.e-12
        high = upper + 1.e-12
        polygon = _clip(active, low, left, right, radius)
        if not polygon:
            raise ValueError("empty initial polygon")
        for _ in range(53):
            trial = (low + high) / 2.
            candidate = _clip(active, trial, left, right, radius)
            if candidate:
                polygon, low = candidate, trial
            else:
                high = trial
        if high <= _EPS:
            return high, None
        u, v = (fsum(col) / len(polygon) for col in zip(*polygon))
        gap = min(a + b * u + c * v for a, b, c in planes())
        if gap <= _EPS or abs(gap - low) > 1.e-12:
            raise ValueError("no resolved linear interval")
        return gap, (u, v, offset + ratio * u)

    offset = 0.
    if local:
        if sg[isolated_tick] <= 0.:
            raise ValueError("no local amplitude sensitivity")
        offset = (reference - sy[isolated_tick]) / sg[isolated_tick]
    gap, point = solve(isolated_tick, offset)
    if point is None and not local and isolated_tick != tick:
        retained = gap
        if sg[tick] <= 0.:
            raise ValueError("no local amplitude sensitivity")
        gap, point = solve(tick, (reference - sy[tick]) / sg[tick])
        isolated_tick = tick
    if point is None:
        raise ValueError("incompatible region constraints")
    return point, gap, isolated_tick, retained


def _check_path(y, tick, anchor, reference):
    if (abs(tick - anchor) > 2 or not 3 <= anchor < len(y) - 3
            or not y[tick] - max(y[i] for i in range(anchor - 3, anchor + 4)
                                  if i != tick) > _EPS):
        raise ValueError("isolated peak outside the declared timing window")
    error = y[tick] - reference
    if not abs(error) <= _AMP:
        raise ValueError("isolated amplitude outside tolerance")
    return error


def _threshold(rows, tick, last_input):
    if len(rows) != 5 or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("target and four complete comparison responses required")
    top = max(rows[0])
    if not last_input <= tick < len(rows[0]) or rows[0].index(top) != tick:
        raise ValueError("total peak moved")
    bound = max(max(rows[0][:last_input]), max(max(y) for y in rows[1:]))
    if not top - bound > _EPS or not 0. < top < 1.:
        raise ValueError("no resolved finite threshold")
    return top - bound, (top + bound) / 2.


def _refine(current, rows, anchor, reference, last_input, run):
    """Use one local fit at the finite solution and keep the better verified gap."""
    if current.mode != "coupled" or current.linear_gap < 1.1 * current.gap:
        return current
    model = current.selected
    # The local variables are additive changes to nominal capacitance and
    # a fractional change to the CURRENT conductance. Keep the global
    # limits relative to the original unscaled model.
    radius = min(.001, .04 - abs(model.distal))
    if radius <= 0.:
        return current
    fraction = model.resistance / current.initial.resistance
    limits = (max(-.001, -.02 - model.middle), min(.001, .02 - model.middle),
              radius, max(.98 * fraction, model.resistance / 86000000) - 1.,
              min(1.02 * fraction, model.resistance / 8600000) - 1.)
    try:
        step, predicted, _, _ = _two_regions(
            rows, anchor, current.peak_tick, current.isolated_tick, reference,
            limits=limits)
        if predicted < 1.1 * current.gap:
            return current
        middle, distal, gain = step
        trial = replace(model, middle=model.middle + middle,
                        distal=model.distal + distal,
                        resistance=round(model.resistance / (1. + gain)))
        _validate_layout(trial, current.initial)
    except ValueError:
        # A non-admissible optional correction cannot replace an accepted fit.
        return current

    # Simulation errors must propagate. Only failure of the finite
    # acceptance checks below is a reason to keep the original candidate.
    final = [v[0] for v in run(trial, range(6))]
    try:
        error = _check_path(final[5], current.isolated_tick, anchor, reference)
        gap, threshold = _threshold(final[:5], current.peak_tick, last_input)
    except ValueError:
        return current
    if gap < 1.1 * current.gap:
        return current
    return replace(current, selected=trial, mode="coupled_refined", gap=gap,
                   linear_gap=predicted, amplitude_error=error, threshold=threshold)


def _checked_tick(predicted, correction, anchor, reference, fixed):
    observed = correction['tick']
    if observed == predicted:
        return predicted
    if (fixed and observed == anchor and abs(predicted - observed) == 1
            and abs(correction['value'] - reference) <= _AMP):
        # No additional resistance correction. _check_path still has to
        # verify the peak against the full neighbourhood after rounding.
        return observed
    raise ValueError("middle peak moved before correction")


def propose(initial, ticks, *, map_tasks=map, refine=False, resolve_conflict=False):
    """Produce one verified design, or raise ValueError on an unsupported case.

    map_tasks can be an executor's ordered map. Work items are independent
    model predictions, never native training or calibration presentations.
    Set refine=True for one additional correction of a coupled fit if its
    linear prediction exceeded the verified finite gap by at least 10%.
    Set resolve_conflict=True for a single fixed-length fit when moving
    inward improves one limiting gap and worsens the other. This case
    does not use refinement and must pass all finite checks.
    """
    if type(refine) is not bool:
        raise ValueError("refine requires a boolean")
    if type(resolve_conflict) is not bool:
        raise ValueError("resolve_conflict requires a boolean")
    return _fit_pair(initial, ticks, _prepare(initial, ticks), map_tasks=map_tasks,
                     refine=refine, resolve_conflict=resolve_conflict)


def _prepare(initial, ticks):
    """Make exactly one cold proposal before choosing the contact bank."""
    packets = _packets(ticks)
    signal = dict(frequency=20000, samples=[[i / 20000., u]
                                           for i, u in enumerate(_signal(ticks))])
    design, nominal = cold.propose(initial, signal, min_resistance=8600000,
                                   max_length=512, max_contacts=128,
                                   tolerance=_AMP, correct_timing=True)
    return packets, design, nominal


def _fit_pair(initial, ticks, prepared, *, map_tasks, refine, resolve_conflict):
    packets, design, nominal = prepared
    if design['status'] != 'check' or design['count'] != 2:
        raise ValueError("two middle contacts and an admitted initial design required")
    _, kinetics = cold._initial_parameters(initial, 20000)
    if kinetics != (20., 20., 1.):
        raise ValueError("unsupported synaptic kinetics")
    start = Layout(design['parameters'][0]['length'], design['middle'], design['resistance'])
    _validate_layout(start, start)
    anchor = design['anchor']
    isolated_tick = design['third']['tick']
    reference = design['references'][2]['value']

    def run(layout, indices, gradients=False):
        _validate_layout(layout, start)
        tasks = [(layout, ticks if i == 5 else packets[i], i == 5, gradients)
                 for i in indices]
        return list(map_tasks(_trace, tasks))

    initial_rows = run(start, range(5))
    if max(abs(x - y) for x, y in zip(initial_rows[0][0], nominal)) > _EPS / 2:
        raise ValueError("initial response mismatch")
    initial_top = max(initial_rows[0][0])
    gaps = tuple(initial_top - max(row[0]) for row in initial_rows[1:])
    cache = {}

    def neighbour(length, indices):
        rows = run(replace(start, length=length), [0] + [i + 1 for i in indices])
        return tuple(max(rows[0][0]) - max(row[0]) for row in rows[1:])

    def measure(length, indices):
        if length not in cache:
            cache[length] = run(replace(start, length=length), range(6), True)
        rows = cache[length]
        return tuple(max(rows[0][0]) - max(rows[i + 1][0]) for i in indices)

    length, coupled = _position(start, gaps, neighbour, measure,
                                resolve_conflict=resolve_conflict)
    fixed = coupled and length == start.length
    if length not in cache:
        measure(length, (0,))
    rows = cache[length]
    top = rows[0][0]
    tick = top.index(max(top))
    _check_path(rows[5][0], isolated_tick, anchor, reference)
    retained = None
    if coupled:
        point, linear, isolated_tick, retained = _two_regions(
            rows, anchor, tick, isolated_tick, reference)
        middle, distal, gain = point
        selected = replace(start, length=length, middle=middle, distal=distal,
                           resistance=round(start.resistance / (1. + gain)))
        _validate_layout(selected, start)
        # One amplitude step after rounding. No other lengths or gains are tried.
        g = [2. * u / selected.resistance
             for u in inp.transmitter(_signal(ticks), 20., 20.)]
        correction = middle_step(g, start.site, 1. + middle, selected.resistance,
                                 anchor, reference)
        isolated_tick = _checked_tick(isolated_tick, correction, anchor, reference, fixed)
        if abs(correction['value'] - reference) > _AMP:
            selected = replace(selected, resistance=correction['resistance'])
    else:
        if tick != isolated_tick:
            raise ValueError("distal-only fit requires coincident peaks")
        response = [Response(tuple(y), tuple(c)) for y, _, c, _ in rows]
        fit = balance(response[0], response[1], response[3], (response[2], response[4]),
                      response[5], tick=tick)
        selected = replace(start, length=length, distal=fit.relative_change)
        linear = fit.predicted_gap

    use_refinement = refine and coupled and not fixed
    final_rows = run(selected, range(6), gradients=use_refinement)
    final = [v[0] for v in final_rows]
    error = _check_path(final[5], isolated_tick, anchor, reference)
    gap, threshold = _threshold(final[:5], tick, ticks[-1])
    mode = "fixed_length" if fixed else "coupled" if coupled else "distal"
    result = Decision(start, selected, mode,
                      isolated_tick, tick, error, gap, threshold, linear, retained)
    if use_refinement:
        return _refine(result, final_rows, anchor, reference, ticks[-1], run)
    return result


@dataclass(frozen=True)
class ExtendedDecision:
    """One extra 86 MOhm contact beyond selected.length on the same branch."""
    base: Decision
    selected: Layout
    tip: int
    peak_tick: int
    linear_gap: float
    gap: float
    threshold: float


def _tip_position(length, first, last):
    tip = 1 + cold.section_count(last - first, 4)
    if not length < tip <= 512:
        raise ValueError("extension must lie beyond the shared contact")
    return tip


def _extension_step(rows, tick, distal, *, probe_row=None):
    """Maximise the smallest tangent gap at the existing comparison peaks.

    The domain also keeps the target maximum at tick. A different peak
    on a displaced input can still invalidate this single proposal.
    """
    if len(rows) != 5 or not abs(distal) <= .04:
        raise ValueError("invalid extension domain")
    if probe_row is not None:
        rows = [*rows, probe_row]
    target, _, slope, _ = rows[0]
    if target.index(max(target)) != tick:
        raise ValueError("extension moved target peak")
    left, right = -.04 - distal, .04 - distal
    for i, v in enumerate(target):
        if i == tick:
            continue
        slack = target[tick] - v - _EPS
        if slack <= 0.:
            raise ValueError("ambiguous target peak")
        change = slope[tick] - slope[i]
        if change > 0.:
            left = max(left, -slack / change)
        elif change < 0.:
            right = min(right, -slack / change)

    lines = []
    corners = [left, right]
    for y, _, derivative, _ in rows[1:]:
        k = y.index(max(y))
        gap = target[tick] - y[k]
        rate = slope[tick] - derivative[k]
        for previous, gradient in lines:
            if gradient != rate:
                point = (previous - gap) / (rate - gradient)
                if left < point < right:
                    corners.append(point)
        lines.append((gap, rate))

    def minimum(step):
        return min(gap + rate * step for gap, rate in lines)

    # Round the fractional capacitance, not the voltages under comparison.
    updated = round(distal + max(corners, key=minimum), 10)
    step = updated - distal
    value = target[tick] + slope[tick] * step
    predicted = value - max(max(v + s * step for v, s in zip(y, derivative))
                            for y, _, derivative, _ in rows[1:])
    if (not left <= step <= right or not abs(updated) <= .04
            or min(minimum(step), predicted) <= _EPS):
        raise ValueError("no resolved extension step")
    return updated, predicted


def propose_extended(initial, ticks, *, map_tasks=map):
    """Design from the initial state and one packet, with no negative records.

    Extend the passive branch at nominal capacitance. Only sections between
    the middle and the former distal contact change capacitance. These lie
    outside the isolated middle path already checked by propose().
    """
    packets = _packets(ticks)
    base = propose(initial, ticks, map_tasks=map_tasks, refine=True, resolve_conflict=True)
    source = inp.transmitter(_signal(ticks), 20., 20.)
    proximal = inp.isolated([v / 86.e6 for v in source], 1)
    refs = cold.references(proximal, ticks)
    tick = refs[-1]['tick']
    tip = _tip_position(base.selected.length, refs[0]['tick'], tick)
    trace = partial(_trace, tip=tip)

    def evaluate(model, gradients):
        _validate_layout(model, base.initial)
        return list(map_tasks(trace, [(model, packet, False, gradients) for packet in packets]))

    rows = evaluate(base.selected, True)
    distal, predicted = _extension_step(rows, tick, base.selected.distal)
    selected = replace(base.selected, distal=distal)
    final = [row[0] for row in evaluate(selected, False)]
    gap, level = _threshold(final, tick, ticks[-1])
    if final[0][tick] - max(final[0][:tick] + final[0][tick+1:]) <= _EPS:
        raise ValueError("ambiguous final peak")
    return ExtendedDecision(base, selected, tip, tick, predicted, gap, level)


@dataclass(frozen=True)
class TipDecision:
    """A development proposal. The nominal extension remains available for audit."""
    nominal: ExtendedDecision
    probe: tuple
    tip_resistance: int
    probe_peak: float
    gap: float
    threshold: float


def _prefix_probe(ticks):
    """Align the third input with the midpoint of a close initial pair."""
    packets = _packets(ticks)
    first, _, third, last = ticks
    # At the left boundary a shorter separation is physically invalid.
    packet = (first, first + 40, max(first + 80, first + 20 + last - third), last)
    if any(b - a < 40 for seq in (ticks, packet) for a, b in zip(seq, seq[1:])):
        raise ValueError("unresolved prefix interval")
    if packet in packets:
        raise ValueError("prefix duplicates a comparison")
    return packet


def _tip_resistance(target, probe, tick, level):
    """One rational estimate using two derivatives of the peak difference.

    For fractional gain s, the gap increment is approximated by
    first*s/(1-second*s/(2*first)). Use a reserve of 10% of the deficit.
    This tangent calculation does not certify the displaced maxima.
    """
    k = probe[0].index(max(probe[0]))
    if probe[0][k] < level - _EPS:
        return 86000000
    deficit = probe[0][k] - target[0][tick]
    first = target[1][tick] - probe[1][k]
    second = target[2][tick] - probe[2][k]
    if (k >= 520 or not all(isfinite(x) for x in (deficit, first, second))
            or deficit <= _EPS or first <= _EPS):
        raise ValueError("unresolved early deficit")
    need = 1.1 * deficit
    slope = first + need * second / (2. * first)
    if slope <= _EPS or not isfinite(slope):
        raise ValueError("unresolved tip gain")
    resistance = round(86.e6 / (1. + need / slope))
    if not 8600000 <= resistance < 86000000:
        raise ValueError("tip gain outside resistance bounds")
    return resistance


def propose_guarded(initial, ticks, *, map_tasks=map):
    """Protect one extension against a constructed early response.

    Only the target, its four single-tick shifts and one probe derived
    from target intervals are used. No calibration or test rows are read.
    """
    probe = _prefix_probe(ticks)
    nominal = propose_extended(initial, ticks, map_tasks=map_tasks)
    tick = nominal.peak_tick

    def evaluate(packets, resistance, derivatives):
        response = partial(_trace, tip=nominal.tip, tip_resistance=resistance,
                           tip_derivatives=derivatives)
        tasks = [(nominal.selected, seq, False, False) for seq in packets]
        return list(map_tasks(response, tasks))

    target, risk = evaluate((ticks, probe), 86000000, True)
    resistance = _tip_resistance(target, risk, tick, nominal.threshold)
    if resistance == 86000000:
        # Keep the threshold already checked against the four shifts.
        bound = max(target[0][tick] - nominal.gap, max(risk[0]))
        return TipDecision(nominal, probe, resistance, max(risk[0]),
                           target[0][tick] - bound, nominal.threshold)

    rows = evaluate(_packets(ticks) + (probe,), resistance, False)
    curves = [row[0] for row in rows]
    gap, _ = _threshold(curves[:5], tick, ticks[-1])
    top = curves[0][tick]
    if top - max(curves[0][:tick] + curves[0][tick+1:]) <= _EPS:
        raise ValueError("ambiguous corrected peak")
    peak = max(curves[-1])
    gap = min(gap, top - peak)
    if gap <= _EPS:
        raise ValueError("unresolved corrected prefix")
    return TipDecision(nominal, probe, resistance, peak, gap, top - gap / 2.)


@dataclass(frozen=True)
class SharedDecision:
    """One synapse at selected.length. Use its resistance for both labels."""
    base: Decision
    selected: Layout
    shared_resistance: int
    probe: tuple
    probe_peak: float
    linear_gap: float | None
    gap: float
    threshold: float


def propose_shared(initial, ticks, *, map_tasks=map):
    """Protect the early response without extending the original branch.

    The isolated middle path lies outside both changes. Fit the shared
    resistance once, then rebalance only the capacitances beyond the middle
    site. A failed finite check ends this proposal.
    """
    probe = _prefix_probe(ticks)
    packets = _packets(ticks)
    base = propose(initial, ticks, map_tasks=map_tasks, refine=True, resolve_conflict=True)
    return _fit_shared(ticks, packets, probe, base, map_tasks=map_tasks)


def _fit_shared(ticks, packets, probe, base, *, map_tasks):
    model = base.selected
    tick = base.peak_tick

    def evaluate(layout, sequences, resistance, *, gain=False, gradients=False):
        _validate_layout(layout, base.initial)
        trace = partial(_trace, shared=True, tip_resistance=resistance,
                        tip_derivatives=gain)
        tasks = [(layout, seq, False, gradients) for seq in sequences]
        return list(map_tasks(trace, tasks))

    target, risk = evaluate(model, (ticks, probe), 86000000, gain=True)
    resistance = _tip_resistance(target, risk, tick, base.threshold)
    if resistance == 86000000:
        peak = max(risk[0])
        return SharedDecision(base, model, resistance, probe, peak, None,
                              min(base.gap, target[0][tick] - peak), base.threshold)

    rows = evaluate(model, packets + (probe,), resistance, gradients=True)
    distal, predicted = _extension_step(rows[:5], tick, model.distal, probe_row=rows[5])
    selected = replace(model, distal=distal)
    curves = [row[0] for row in evaluate(selected, packets + (probe,), resistance)]
    gap, _ = _threshold(curves[:5], tick, ticks[-1])
    top = curves[0][tick]
    peak = max(curves[5])
    gap = min(gap, top - peak)
    if gap <= _EPS:
        raise ValueError("unresolved shared prefix")
    threshold = top - gap / 2.
    if (top - max(curves[0][:tick] + curves[0][tick+1:]) <= _EPS or
            max(curves[0][:tick]) >= threshold - _EPS / 2.):
        raise ValueError("ambiguous shared peak or early crossing")
    return SharedDecision(base, selected, resistance, probe, peak, predicted, gap, threshold)
