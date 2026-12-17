"""Bounded calibration steps for the 20 kHz four-pulse development protocol."""
from math import floor, fsum, isfinite

from .common_affine_region import Affine, Region


def correct_tip(ohms, gap, slope, initial_slope, reserve):
    """One correction. Slopes refer to fractional conductance at each point.

    Extrapolate the last slope loss once to allow for curvature. This is
    a proposal only. Require a direct simulation before accepting a level.
    """
    if (type(ohms) is not int or ohms < 1 or
            not all(map(isfinite, (gap, slope, initial_slope, reserve))) or
            gap >= 0 or min(slope, initial_slope, reserve) <= 0):
        raise ValueError("need a failed contrast and increasing response")
    conservative = slope - max(0., initial_slope - slope)
    if conservative <= 0:
        raise ValueError("unresolved curvature")
    result = floor(ohms / (1 + (reserve - gap) / conservative))
    if not 0 < result < ohms:
        raise ValueError("no finite conductance proposal")
    return result


def onset_regions(region, comparisons, guard, *, through, max_paths=24):
    """Partition only ambiguous switching signs until the last required rise.

    comparisons(history) yields signed (constant, dx, dy, tick) for remaining
    in the current state, assuming no additional edges. A guard around equality
    admits both outcomes. Returns an outer cover, never a feasibility claim.
    """
    if (not region.vertices or not isfinite(guard) or guard < 0 or
            type(through) is not int or through < 0 or max_paths < 1):
        raise ValueError("invalid bounds")
    live = [((), region)]
    final = []
    while live:
        history, domain = live.pop()
        start = history[-1] + 1 if history else 0
        for c, x, y, tick in comparisons(history):
            if tick < start:
                continue
            if tick != start or tick > through:
                raise ValueError("incomplete edge coverage")
            start += 1
            keep = Affine(c, x, y)
            switch = domain.restrict(-keep, -guard)
            domain = domain.restrict(keep, -guard)
            if switch.vertices:
                seq = history + (tick,)
                (final if len(seq) == 7 else live).append((seq, switch))
                if len(final) + len(live) + bool(domain.vertices) > max_paths:
                    raise ValueError("edge budget exceeded")
            if not domain.vertices:
                break
        else:
            raise ValueError("unresolved fourth rise")
    return sorted(final, key=lambda pair: pair[0])


def calibrated_level(target, negatives, last, reserve):
    """Maximise balanced clearance, including early firing of the target."""
    if not 0 < last < len(target) or not isfinite(reserve) or reserve <= 0:
        raise ValueError("invalid time or reserve")
    def peak(values):
        if not values or not all(map(isfinite, values)):
            raise ValueError("incomplete response")
        return max(values)
    peaks = []
    for row in negatives:
        if len(row) != len(target):
            raise ValueError("unequal response lengths")
        peaks.append(peak(row))
    if not peaks:
        raise ValueError("missing controls")
    low = max(peak(target[:last]), *peaks)
    high = peak(target[last:])
    level = low + (high - low) / 2
    if not low + reserve < level < high - reserve:
        raise ValueError("insufficient separation")
    return level


def aligned_delays(rises, minimum):
    """Align the selected four arrivals after a common propagation time."""
    if (len(rises) != 4 or type(minimum) is not int or minimum < 0 or
            any(type(x) is not int or x < 0 for x in rises) or
            any(a >= b for a, b in zip(rises, rises[1:]))):
        raise ValueError("four ordered rising edges required")
    return [minimum + rises[-1] - x for x in rises]


def train_axonal(stem, controls, response, last, reserve, minimum):
    """Fit delays from the target and threshold from development responses.

    The caller supplies recorded or reconstructed stem edges and a response
    function returning the pre-spike potential. Pass only development controls.
    """
    if (len(stem) != 8 or any(type(x) is not int or x < 0 for x in stem)
            or any(a >= b for a, b in zip(stem, stem[1:]))):
        raise ValueError("incomplete target")
    delays = aligned_delays(stem[::2], minimum)
    target = response(stem, delays)
    level = calibrated_level(target, (response(c, delays) for c in controls),
                             last, reserve)
    return delays, level


def train_dendritic(layout, center, early, controls, peak_tick, reserve=4e-10, *,
                    middle_contacts=2):
    """Fit the shared end contact of an existing two-region layout.

    Use at most two tangent proposals, stop if the peak moves, and
    calibrate with exact trajectories only. No alteration of middle
    contacts or their isolated response is possible in this step.
    """
    from .dendr_region_design import _packets, _trace, _validate_layout

    _validate_layout(layout, layout)
    controls = tuple(controls)
    for packet in (center, early, *controls):
        _packets(packet)
    if type(peak_tick) is not int or not center[-1] <= peak_tick < 30001:
        raise ValueError("invalid target peak")
    if not isfinite(reserve) or reserve <= 0:
        raise ValueError("invalid margin")
    nominal = 86_000_000

    def trace(packet, ohms, gradients=False):
        return _trace((layout, packet, False, False), tip_resistance=ohms,
                      shared=True, middle_contacts=middle_contacts, tip_derivatives=gradients)

    def contrast(ohms):
        goal, dg, _ = trace(center, ohms, True)
        foil, df, _ = trace(early, ohms, True)
        k = foil.index(max(foil))
        if goal.index(max(goal)) != peak_tick or k >= center[-1]:
            raise ValueError("unsupported peak location")
        return goal[peak_tick] - foil[k], dg[peak_tick] - df[k]

    gap, slope = contrast(nominal)
    tip = nominal
    if gap < 0:
        tip = correct_tip(nominal, gap, slope, slope, 2 * reserve)
        gap, local = contrast(tip)
        if gap < 0:
            tip = correct_tip(tip, gap, local, slope * (nominal / tip), 2 * reserve)

    target = trace(center, tip)[0]
    if target.index(max(target)) != peak_tick:
        raise ValueError("target peak moved")
    foil = trace(early, tip)[0]
    if target[peak_tick] - max(foil) <= 2 * reserve:
        raise ValueError("unresolved early response")
    negatives = [foil] + [trace(p, tip)[0] for p in controls]
    level = calibrated_level(target, negatives, center[-1], reserve)
    return tip, level


def _source(packet):
    if (len(packet) != 4 or packet[0] != 20 or packet[-1] != 520 or
            any(type(x) is not int for x in packet) or
            any(b - a < 40 for a, b in zip(packet, packet[1:]))):
        raise ValueError("four resolved inputs at 20 kHz required")
    return tuple(t for x in packet for t in (x, x + 20))


def _comparisons(packet, edges, end):
    """Signed switching constraints for a prescribed history, two-tick return."""
    source = _source(packet)
    previous = older = False
    pulse = False
    state = drive = feedback = c = x = y = 0.
    for tick in range(end + 1):
        if tick in source:
            pulse = not pulse
        state += (pulse - state) / (5 if older and not pulse else 20)
        drive += (state - drive) / 5
        feedback += (-2 * older - feedback) / 5
        c += ((0. if previous else drive) - c) / 28.8
        x += ((0. if previous else feedback) - x) / 28.8
        y += (-float(previous) - y) / 28.8
        high = previous != (tick in edges)
        sign = 1 if high else -1
        yield sign * c, sign * x, sign * (y - float(not previous)), tick
        older, previous = previous, high


def stem_cover(center, edges, foil, *, guard=1e-12):
    """A104 box only. Cover through rise four, not subsequent recovery."""
    _source(center)
    _source(foil)
    if (len(edges) != 8 or any(type(x) is not int or not 0 <= x <= 30000
                               for x in edges) or
            any(b <= a for a, b in zip(edges, edges[1:])) or
            not isfinite(guard) or guard < 0):
        raise ValueError("invalid target history")
    first = min(set(center) ^ set(foil), default=None)
    if first is None:
        raise ValueError("distinct control required")
    box = Region.box(1.6, 2.4, .016, .024)
    for c, x, y, _ in _comparisons(center, edges, 30000):
        box = box.restrict(Affine(c, x, y), -guard)
        if not box.vertices:
            raise ValueError("unreachable target history")

    def signs(history):
        for c, x, y, k in _comparisons(foil, history, 540):
            # The deterministic prefix is identical even at a switching tie.
            if k < first:
                yield (-1. if k in edges else 1.), 0., 0., k
            else:
                yield c, x, y, k

    return onset_regions(box, signs, guard, through=540)


def fit_stem(center, controls, gain, turn_on, *, reserve=4e-10):
    """Train the direct shared segment with four delay lines.

    The A104 profile has one active segment and 40 fixed ticks after
    each variable delay. The gain and activation level are given.
    """
    from .axone_development_response import _active, _soma

    if not (1.6 <= gain <= 2.4 and .016 <= turn_on <= .024):
        raise ValueError("outside the development box")

    def stem(packet):
        line = _active(_source(packet), gain=gain, threshold=turn_on)
        if len(line) != 8:
            raise ValueError("unexpected stem pulse count")
        return line

    def response(line, delays):
        rows = [_soma(tuple(k + delay + 40 for k in line)) for delay in delays]
        return [fsum(v) / 4 for v in zip(*rows)]

    target = stem(center)
    foils = [stem(p) for p in controls]
    delays = aligned_delays(target[::2], 40)
    goal = response(target, delays)
    negatives = [response(line, delays) for line in foils]
    if negatives and max(map(max, negatives)) >= max(goal) - 2 * reserve:
        # Move the offending internal arrival further from coincidence.
        worst = foils[max(range(len(foils)), key=lambda i: max(negatives[i]))]
        shifts = [(i, b-a) for i, (a, b) in enumerate(zip(target[::2], worst[::2]))
                  if a != b]
        # A coupled third/fourth displacement leaves the final delay fixed.
        if len(shifts) == 2 and shifts[0][0] == 2 and shifts[1] == (3, shifts[0][1]):
            shifts.pop()
        if len(shifts) == 1 and shifts[0][0] in (1, 2) and abs(shifts[0][1]) == 1:
            i, delta = shifts[0]
            delays[i] += delta
            goal = response(target, delays)
            negatives = [response(line, delays) for line in foils]
    return delays, calibrated_level(goal, negatives, center[-1], reserve)
