"""One local proposal from recorded conductances on a shared Bio branch.

The experiment is restricted to the passive, unidirectional 25 pF branch.
No spike feedback, training certificate, calibration or independent test.
"""
import math

from .native_evidence import require


def _vector(x, n):
    require(len(x) == n and all(type(v) in (float, int) and math.isfinite(v) for v in x),
            'shared_missing_or_nonfinite_sample')


def _peak(x, start, stop):
    k = max(range(start, stop), key=x.__getitem__)
    return dict(tick=k, value=x[k])


def _distance(a, b):
    require(len(a) == len(b), 'shared_different_clocks')
    return max(abs(u-v) for u, v in zip(a, b))


def _smooth(x, alpha, count):
    """Passive sections are evaluated from the tip to the soma in the same tick."""
    for _ in range(count):
        u = 0.
        result = []
        for v in x:
            u += alpha * (v-u)
            result.append(u)
        x = result
    return x


def _gate(x, g, alpha, resistance, source=False):
    """Linear transfer of a difference through a recorded active contact.

    For a distal source the potential is relative to the resting level -1.
    For a downstream contact the additive term cancels between two traces.
    """
    u = 0.
    result = []
    for v, conductance in zip(x, g):
        z = conductance * resistance
        a = 1. + z
        require(z >= 0. and alpha*a*a <= 1., 'shared_outside_monotone_regime')
        u += alpha * a * (v + (z if source else 0.) - a*u)
        result.append(u)
    return result


def _profile(x, split):
    return dict(early=_peak(x, 0, split), late=_peak(x, split, len(x)))


def _effect(old, new):
    return {k:new[k]['value']-old[k]['value'] for k in ('early', 'late')}


def _contrasts(traces, stop, anchor, noise):
    """Omission effects at identical ticks. A surviving peak has no unique owner."""
    full, first, second, repeat = traces
    peak = _peak(full, 0, stop)
    k = peak['tick']
    require(0 < k < anchor < stop-1 and full[k] > max(full[k-1], full[k+1])+noise,
            'shared_unresolved_direction')
    require(_distance(full, repeat) <= noise, 'shared_reference_drift')
    rows = []
    for omitted in (first, second):
        p = _peak(omitted, 0, stop)
        require(0 < p['tick'] < stop-1 and p['value'] > noise, 'shared_unresolved_omission')
        rows.append(dict(peak=p, at_peak=full[k]-omitted[k],
                         at_anchor=full[anchor]-omitted[anchor]))
    require(rows[1]['peak']['tick'] < k < rows[0]['peak']['tick'] and
            all(r['at_peak'] > noise and r['at_anchor'] > noise for r in rows),
            'shared_unconfirmed_overlap')
    return dict(full=peak, without_first=rows[0], without_second=rows[1], anchor=anchor,
                repeat_error=_distance(full, repeat), individual_assignment=False)


def predict(*, traces, conductances, muted, original, restored, current,
            length, middle, anchor, valley, split, alpha, resistance, noise=1e-10):
    """Propose exactly one additional passive section, or reject the experiment.

    Inputs are aligned recordings validated by the native readers. The first
    contact in the old control is immediately distal to the middle one.
    """
    n = len(current)
    require(len(traces) == 4 and len(conductances) == 3 and
            all(type(k) is int for k in (length, middle, anchor, valley, split)) and
            1 < middle < length <= n and 0 < split < anchor < valley < n and
            0. < alpha < 1. and 0. < resistance < math.inf and 0. < noise < math.inf,
            'shared_configuration')
    for x in (*traces, *conductances, muted, original, restored, current):
        _vector(x, n)
    contrast = _contrasts(traces, valley, anchor, noise)
    distal, mid, near = conductances
    source = _gate([0.]*n, distal, alpha, resistance, source=True)

    def downstream(x):
        x = _gate(x, mid, alpha, resistance)
        x = _smooth(x, alpha, middle-2)
        x = _gate(x, near, alpha, resistance)
        return _smooth(x, alpha, 1)  # Soma

    front = _smooth(source, alpha, length-middle-1)
    old = downstream(source)
    contribution = downstream(front)
    baseline = _profile(current, split)
    residuals = dict(
        restoration=_distance(original, restored),
        original=_distance(original, [m+d for m,d in zip(muted, old)]),
        current=_distance(current, [m+d for m,d in zip(muted, contribution)]),
        isolated=_distance(traces[0], _smooth(front, alpha, middle+1)),
        reference=contrast['repeat_error'])
    require(max(residuals.values()) <= noise, 'shared_reconstruction_failed')
    # One spatial increment. The more proximal active sections stay in place.
    shifted = _smooth(front, alpha, 1)
    increment = downstream([s-v for s,v in zip(shifted, front)])
    projected = [u+d for u,d in zip(current, increment)]
    after = _profile(projected, split)
    delta = _effect(baseline, after)
    margin = 4*noise
    eligible = (delta['early'] < -margin and delta['late'] > margin and
                after['late']['value']-after['early']['value'] > margin)
    return dict(status='one_target' if eligible else 'stop', windows=int(eligible),
                old_length=length, new_length=length+1, contrast=contrast, residuals=residuals,
                baseline=baseline, forecast=after, change=delta, tolerance=margin,
                predicted_isolated=_peak(_smooth(traces[0], alpha, 1), 0, valley),
                training_certificate=False, test_used=False), projected


def assess(proposal, screen):
    """Test the signs and the numerical forecast separately, with no follow-up jobs."""
    require(proposal['status'] == 'one_target' and proposal['windows'] == 1 and
            screen['status'] in ('requires_Cal_foils', 'nonseparable') and
            screen['Test_used'] is False, 'shared_unapproved_measurement')
    observed = dict(early=dict(tick=screen['early_tick'],value=screen['early_maximum']),
                    late=dict(tick=screen['post_last_tick'],value=screen['post_last_maximum']))
    delta = _effect(proposal['baseline'], observed)
    errors = _effect(proposal['forecast'], observed)
    signs = delta['early'] < 0 and delta['late'] > 0
    gap = observed['late']['value']-observed['early']['value']
    fits = all(abs(errors[k]) <= proposal['tolerance'] and
               observed[k]['tick'] == proposal['forecast'][k]['tick'] for k in observed)
    return dict(observed=observed, change=delta, errors=errors, signs=signs, gap=gap,
                matches=signs and gap > 0 and fits, next_windows=0, calibration_complete=False,
                training_certificate=False, test_used=False)
