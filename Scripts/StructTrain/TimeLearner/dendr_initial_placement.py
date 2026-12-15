"""One estimate of the distance of a shared synapse from the soma.

Use the measured burst, a high-threshold Bio model and its physical limits.
The drive from the most distal synapse is propagated through the actual
proximal conductances. No inhibited model or observed output is an input.
"""
from math import floor, isfinite

from . import dendr_input_prediction as inp
from . import dendr_shared_step as step
from .native_evidence import require


def shared_drive(groups, length, middle):
    """Distal contribution with the transfer coefficients of the full burst."""
    require(type(length) is int and type(middle) is int and length > middle > 1,
            'placement_site_order')
    require(len(groups) == 3 and len(groups[0]) > 0 and
            len({len(v) for v in groups}) == 1, 'placement_missing_trace')
    distal, mid, near = groups
    x = step._gate([0.] * len(distal), distal, .2, 1.e7, source=True)
    x = step._smooth(x, .2, length - middle - 1)
    x = step._gate(x, mid, .2, 1.e7)
    x = step._smooth(x, .2, middle - 2)
    x = step._gate(x, near, .2, 1.e7)
    return step._smooth(x, .2, 1)


def estimate(drive, anchor, split, length, limit, alpha):
    """First moment of the passive impulse response, not an exact peak delay."""
    n = len(drive)
    step._vector(drive, n)
    require(all(type(i) is int for i in (anchor, split, length, limit))
            and 2 < split <= anchor < n and 1 < length < limit and 0 < alpha < 1,
            'placement_invalid_domain')
    peak = step._peak(drive, 0, split)
    k = peak['tick']
    require(0 < k < split-1 and peak['value'] > 0 and
            all(peak['value'] > drive[i]+1.e-10 for i in range(split) if i != k),
            'placement_unresolved_early_drive')
    delay = (1.-alpha)/alpha
    count = floor((anchor-k)/delay + .5)
    require(0 < count <= limit-length, 'placement_exceeds_bounds')
    return dict(peak=peak, anchor=anchor, mean_ticks_per_section=delay,
                added_sections=count, old_length=length, new_length=length+count)


def propose(model, stimulus):
    """A fixed structural step. A positive gap is necessary only."""
    signal, edges = inp.input_series(stimulus)
    length, middle, banks, kinetics = inp._contacts(model, stimulus['frequency'])
    cfg = model['configuration']
    bounds = cfg['search']['bounds']
    require(len(bounds) == 4 and len(cfg['model']['inputs']) == 4,
            'placement_bound_count')
    limits = [cfg['model']['maximum_cable_length']]
    for p, b in zip(model['parameters'], bounds):
        require(b['minimum_length'] <= p['length'] <= b['maximum_length'] and
                b['minimum_resistance'] <= p['resistance'] <= b['maximum_resistance'] and
                b['minimum_synapses'] <= p['synapses'] <= b['maximum_synapses'],
                'placement_parent_outside_bounds')
    limits.extend(b['maximum_length'] for b in bounds[:2])
    series = inp.transmitter(signal, *kinetics)
    groups = [[sum(row) for row in zip(*site)] for site in inp.conductances(series, banks)]
    split = edges[-1]
    near = inp.isolated(groups[2], 1)
    anchor = step._peak(near, split, len(near))['tick']
    require(split < anchor < len(near)-1 and near[anchor] > max(near[anchor-1], near[anchor+1]),
            'placement_unresolved_anchor')
    before = inp.whole(groups, length, middle)
    old = step._profile(before, split)
    require(old['early']['value'] >= old['late']['value'], 'placement_already_positive')
    drive = shared_drive(groups, length, middle)
    plan = estimate(drive, anchor, split, length, min(limits), .2)
    after = inp.whole(groups, plan['new_length'], middle)
    require(all(isfinite(x) and 0 <= x < model['threshold'] for x in before+after),
            'placement_requires_passive_model')
    new = step._profile(after, split)
    change = step._effect(old, new)
    margin = new['late']['value']-new['early']['value']
    good = change['early'] < -4.e-10 and change['late'] > 4.e-10 and margin > 4.e-10
    plan.update(baseline=old, forecast=new, gap=margin, change=change, split=split,
                status='verify' if good else 'stop', new_trials=0, proposals=1,
                calibrated=False, training_certificate=False, test_used=False)
    return plan, drive, before, after
