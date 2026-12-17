"""Train both short-packet development models from a common input."""
from . import common_contrast_training as tr
from . import dendr_layout_choice as choice
from . import dendr_region_design as region


def panel(center):
    t = tuple(center)
    tr._source(t)
    rows = region._packets(t) + ((20, t[1]-1, t[2]-1, 520), region._prefix_probe(t))
    if len(set(rows)) != 7:
        raise ValueError("duplicate development packet")
    for row in rows:
        tr._source(row)
    return rows


def stimulus(ticks):
    return dict(isi_s=[(b-a)/20000. for a, b in zip((0, *ticks), ticks)],
                expected_source_ticks=list(ticks))


def separate_rises(target, controls, gain, turn_on):
    """Cross one switching boundary for a coincident second rise."""
    from .axone_development_response import _active

    def line(p):
        return _active(tr._source(p), gain=gain, threshold=turn_on)

    goal = line(target)
    if len(goal) != 8:
        raise ValueError("unexpected stem pulse count")
    pairs = [(p, line(p)) for p in (target, *controls)]
    twins = [(p, seq) for p, seq in pairs[1:] if seq[::2] == goal[::2]]
    if not twins:
        return turn_on
    if len(twins) != 1 or abs(twins[0][0][1] - target[1]) != 1:
        raise ValueError("unresolved onset collision")

    def boundaries(p, seq):
        if len(seq) != 8:
            raise ValueError("unexpected stem pulse count")
        return [(k, -(a+x*gain)/y) for a, x, y, k in
                tr._comparisons(p, seq, seq[2]) if y]

    # Delay the later input's rise, without deliberately moving the earlier one.
    later = max(pairs[0], twins[0], key=lambda pair: pair[0][1])
    edge = dict(boundaries(*later))[later[1][2]]
    if not turn_on < edge < .024:
        raise ValueError("no admissible switch")
    upper = min([.024] + [v for pair in pairs for _, v in boundaries(*pair)
                          if v > edge])
    proposal = (edge + upper) / 2
    if not edge < proposal < upper:
        raise ValueError("unresolved boundary")
    turn_on = proposal
    if any(line(p)[::2] == line(target)[::2] for p in controls):
        raise ValueError("unresolved onset collision")
    return turn_on


def moving_prefix(layout, target, controls, tick, tip, level, contacts):
    """Estimate a nearby early maximum, then allow one conductance change."""
    early = controls[-1]
    def packet(offset):
        p = (*early[:2], early[2]+offset, early[3])
        tr._source(p)
        return p

    def response(p, derivatives=False):
        return region._trace((layout, p, False, False), shared=True,
                             tip_resistance=tip, middle_contacts=contacts,
                             tip_derivatives=derivatives)

    def peak(offset):
        return max(response(packet(offset))[0])

    # The prefix construction places the third pulse near a local maximum.
    boundary = early[2] == early[1] + 40
    middle, right = map(peak, (0, 1))
    left = middle if boundary else peak(-1)
    if boundary and right <= middle:
        return tip, level
    direction = 1 if right >= left else -1
    if max(left, right) < level - 4e-10:
        return tip, level
    near = max(left, right)
    far = peak(2*direction)
    curvature = middle - 2*near + far
    if curvature >= 0:
        raise ValueError("unbounded prefix estimate")
    position = 1 + (middle - far)/(2*curvature)
    if not 0 <= position <= 8:
        raise ValueError("prefix outside local fit")
    offset = direction * round(position)
    candidates = {packet(j) for j in (-1, 1, 2*direction, offset-1, offset, offset+1)
                  if early[2]+j >= early[1]+40}
    worst = max(sorted(candidates), key=lambda p: max(response(p)[0]))
    y, dy, ddy = response(target, True)
    z, dz, ddz = response(worst, True)
    k = z.index(max(z))
    gap = y[tick]-z[k]
    slope = dy[tick]-dz[k]
    if k >= target[-1] or slope <= 0 or gap >= 0:
        raise ValueError("unsupported prefix correction")
    safe = slope + min(0., -gap/slope * (ddy[tick]-ddz[k]))
    tip = tr.correct_tip(tip, gap, safe, safe, 8e-10)
    y = response(target)[0]
    if y.index(max(y)) != tick:
        raise ValueError("target peak moved")
    negatives = (response(p)[0] for p in sorted(candidates.union(controls)))
    return tip, tr.calibrated_level(y, negatives, target[-1], 4e-10)


def axonal(center, gain, turn_on):
    target, *controls = panel(center)
    turn_on = separate_rises(target, controls, gain, turn_on)
    delays, level = tr.fit_stem(target, controls, gain, turn_on)
    return dict(center=list(target), input=stimulus(target), source="stem",
                preflight=True, gain=gain, turn_on=turn_on, delays=delays,
                threshold=level)


def dendritic(center, recipe, name, native, map_tasks=map):
    target, *controls = panel(center)
    result = choice.fit_development(recipe, stimulus(target), name, native,
                                    map_tasks=map_tasks)
    if isinstance(result.decision, choice.four.FourSiteDecision):
        plan = result.decision.placement
        tasks = [(plan.selected, plan.tip, row, False) for row in (target, *controls)]
        goal, *negatives = map_tasks(choice.four._run, tasks)
        level = tr.calibrated_level(goal, negatives, target[-1], 4e-10)
        if result.decision.joint_peak >= level - 4e-10:
            raise ValueError("joint delay reaches calibrated threshold")
        return dict(result.request(), threshold=level)
    if isinstance(result.decision, choice.SingleContact):
        initial = result.decision
        tip, level = tr.train_dendritic(initial.selected, target, controls[-1],
                                       controls[:-1], initial.peak_tick, middle_contacts=1)
        tip, level = moving_prefix(initial.selected, target, controls, initial.peak_tick,
                                   tip, level, 1)
        return dict(result.request(), shared_resistance=tip, threshold=level)
    if not isinstance(result.decision, region.SharedDecision):
        raise ValueError("unsupported single-contact layout")
    initial = result.decision.base
    layout = initial.selected
    tip, level = tr.train_dendritic(layout, target, controls[-1], controls[:-1],
                                   initial.peak_tick)
    return dict(ticks=list(target), site=layout.site, length=layout.length,
                resistance=layout.resistance, middle_scale=1+layout.middle,
                distal_scale=1+layout.distal, shared_resistance=tip, threshold=level)
