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


def axonal(center, gain, turn_on):
    target, *controls = panel(center)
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
