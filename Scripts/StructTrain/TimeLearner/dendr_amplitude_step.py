"""A single resistance intervention for the already aligned third path.

Differentiate the response to the conductance scale of two equal contacts.
The Newton iterates are algebraic estimates, never native trial requests.
"""
from . import dendr_input_prediction as inp
from . import dendr_shared_step as step
from .native_evidence import number, require


def sensitivity(g, length, scale, *, middle_scale=1.):
    """Derivative with respect to the conductance multiplier of one active site.

    Capacitance changes apply to sections 2 through length, including
    the synaptic section. Section 1 and the soma retain the reference value.
    """
    require(type(length) is int and length >= 1 and number(scale) > 0 and
            .98 <= number(middle_scale) <= 1.02 and (length > 1 or middle_scale == 1.),
            'amplitude_invalid_region')
    alpha = .2/middle_scale
    voltage, slope = [], []
    x = dx = 0.
    for value in g:
        z = number(value)*1e7
        a = 1.+scale*z
        require(z >= 0. and alpha*a*a <= 1., 'amplitude_unstable_gain')
        dx += alpha*(z*(2.*a-1.-2.*a*x)-a*a*dx)
        x += alpha*a*(scale*z-a*x)
        voltage.append(x)
        slope.append(dx)

    def downstream(seq):
        if middle_scale == 1.:
            return step._smooth(seq, .2, length)
        return step._smooth(step._smooth(seq, alpha, length-2), .2, 2)

    return downstream(voltage), downstream(slope)


def middle_step(g, length, middle_scale, resistance, anchor, reference):
    """One local proposal for equal contacts in the middle region.

    g is their combined conductance. The anchor must be measured on the
    unchanged proximal path. Recompute the trace after rounding to ohms
    and check the response to the whole packet separately.
    """
    require(type(length) is int and length >= 2 and type(anchor) is int and
            2 <= anchor < len(g)-2 and number(reference) > 0 and
            type(resistance) is int and resistance > 0, 'amplitude_step_arguments')
    y, dy = sensitivity(g, length, 1., middle_scale=middle_scale)
    k = max(range(anchor-2, anchor+3), key=y.__getitem__)
    require(0 < k < len(g)-1 and y[k] > max(y[k-1], y[k+1]) and dy[k] > 0,
            'amplitude_local_maximum_or_slope')
    gain = 1.+(reference-y[k])/dy[k]
    require(gain > 0, 'amplitude_outside_domain')
    updated = round(resistance/gain)
    require(50*abs(updated-resistance) <= resistance, 'amplitude_outside_domain')
    return dict(tick=k, value=y[k], slope=dy[k], gain=gain, resistance=updated)


def solve(g, length, anchor, reference, tolerance, maximum_scale):
    """One local monotone solve, at most four derivatives. No discrete grid search."""
    require(0 < number(tolerance) < number(reference) and 2 <= anchor < len(g)-2
            and 1 < number(maximum_scale), 'amplitude_bad_arguments')
    scale, history = 1., []
    for _ in range(4):
        y, dy = sensitivity(g,length,scale)
        k = max(range(anchor-2,anchor+3),key=y.__getitem__)
        require(0 < k < len(g)-1 and y[k] > max(y[k-1],y[k+1]) and dy[k] > 0,
                'amplitude_local_maximum_or_slope')
        error = reference-y[k]
        history.append(dict(scale=scale,tick=k,value=y[k],slope=dy[k],error=error))
        if abs(error) <= tolerance*.1:
            return scale,history
        scale += error/dy[k]
        require(1. < scale <= maximum_scale, 'amplitude_outside_domain')
    raise ValueError('amplitude_no_local_solution')


def propose(model, stimulus, reference):
    signal, edges = inp.input_series(stimulus)
    length, middle, banks, kinetics = inp._contacts(model,stimulus['frequency'])
    cfg = model['configuration']
    tol = cfg['search']['tolerances']
    require(tol['amplitude_relative'] == 0 and tol['sync'] == .0001 and
            banks[1][0] == banks[1][1], 'amplitude_unsupported_tolerances')
    amplitude = tol['amplitude_absolute']
    contacts = inp.conductances(inp.transmitter(signal,*kinetics),banks)
    g = [[sum(row) for row in zip(*site)] for site in contacts]
    near = inp.isolated(g[2],1)
    anchor = step._peak(near,edges[-1],len(signal))['tick']
    scale,history = solve(g[1][:anchor+4],middle,anchor,reference,amplitude,
                          banks[1][0]/cfg['model']['configured_minimum_resistance'])
    resistance = round(banks[1][0]/scale)
    require(cfg['model']['configured_minimum_resistance'] <= resistance < banks[1][0],
            'amplitude_no_new_resistance')
    new_mid = [2.*(x*(1./resistance)) for x in inp.transmitter(signal,*kinetics)]
    path = inp.isolated(new_mid,middle)
    k = step._peak(path,anchor-2,anchor+3)['tick']
    require(path[k] > max(path[k-1],path[k+1]), 'amplitude_unresolved_peak')
    old = inp.whole(g,length,middle)
    new = inp.whole([g[0],new_mid,g[2]],length,middle)
    baseline,forecast = (step._profile(x,edges[-1]) for x in (old,new))
    before = baseline['late']['value']-baseline['early']['value']
    gap = forecast['late']['value']-forecast['early']['value']
    error = path[k]-reference
    eligible = (abs(error) <= amplitude and abs(k-anchor) <= 2 and
                gap > 0 and max(new) < model['threshold'])
    return dict(status='one_pair' if eligible else 'stop', history=history, anchor=anchor,
                fixed_inputs=model['parameters'], reference=reference, resistance=resistance,
                peak_tick=k, amplitude=path[k], error=error, amplitude_tolerance=amplitude,
                offset=k-anchor, baseline=baseline, forecast=forecast, gap=gap, old_gap=before,
                change=step._effect(baseline,forecast), maximum_pairs=int(eligible),
                high_target_limit=int(eligible), calibrated=False, test_used=False), path, new
