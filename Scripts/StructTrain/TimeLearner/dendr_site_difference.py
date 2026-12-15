"""Symmetric finite differences on an unidirectional 25 pF Bio branch.

Split the change in somatic potential by the site whose conductance
changed. This is an algebraic attribution along two given trajectories,
not a measurement with a contact disabled. Use only below firing.
"""
from math import fsum

from . import dendr_input_prediction as inp
from . import dendr_shared_step as step
from .native_evidence import require


def _contact(previous, inputs, conductances):
    """Propagate incoming differences, adding one term for the local site.

    u = A(z) u_prev + B(z) v + C(z) with z = R g, v the upstream
    potential, B = .2 (1+z), A = 1 - B (1+z), C = B z.
    Use d(x y) = mean(x) d(y) + mean(y) d(x) for *finite* changes.
    The mean of A is not A of the mean conductance.
    """
    outputs = [step._gate(v, g, .2, 1.e7, source=True)
               for v, g in zip(inputs, conductances)]
    terms = [[] for _ in range(len(previous) + 1)]
    for k, (g, h) in enumerate(zip(*conductances)):
        z, w = 1.e7*g, 1.e7*h
        a = 1. - .1*((1.+z)**2 + (1.+w)**2)
        b = .1*(2.+z+w)
        u = .5*(outputs[0][k-1]+outputs[1][k-1]) if k else 0.
        v = .5*(inputs[0][k]+inputs[1][k])
        local = .2*(w-z)*(1.+z+w + v - (2.+z+w)*u)
        for i, series in enumerate(terms):
            drive = b*previous[i][k] if i < len(previous) else local
            series.append(a*(series[-1] if k else 0.) + drive)
    return outputs, terms


def _split(left, right, length, middle):
    require(type(length) is int and type(middle) is int and 1 < middle < length <= 512,
            'difference_site_order')
    require(len(left) == len(right) == 3 and len(left[0]) > 0, 'difference_sites')
    n = len(left[0])
    for g in (*left, *right):
        step._vector(g, n)
    signals = [[0.]*n, [0.]*n]
    terms = []
    passive = length-middle-1, middle-2, 1  # final section is the soma
    for g, h, count in zip(left, right, passive):
        signals, terms = _contact(terms, signals, (g, h))
        signals = [step._smooth(x, .2, count) for x in signals]
        terms = [step._smooth(x, .2, count) for x in terms]
    require(all(0 <= min(v) and max(v) < 100. for v in signals),
            'difference_threshold')
    residual = max(abs(b-a-fsum(parts))
                   for a, b, *parts in zip(*signals, *terms))
    require(residual <= 4.e-10, 'difference_residual')
    return signals, terms, residual


def contrast(model, reference, changed):
    """Compare two complete packets with a common last pulse, changed minus reference.

    Return both predictions and signed time series as well as late-peak
    contributions. A moving or tied maximum has no single comparison tick.
    """
    length, middle, banks, kinetics = inp._contacts(model, 20000)
    pairs = [inp.input_series(x) for x in (reference, changed)]
    split = pairs[0][1][-1]
    require(split == pairs[1][1][-1], 'difference_last_pulse')
    groups = []
    for signal, _ in pairs:
        contacts = inp.conductances(inp.transmitter(signal, *kinetics), banks)
        groups.append([[sum(row) for row in zip(*site)] for site in contacts])
    signals, terms, residual = _split(*groups, length, middle)
    peaks = [step._peak(x, split, len(x)) for x in signals]
    k = peaks[0]['tick']
    require(k == peaks[1]['tick'] and split < k < len(signals[0])-1 and
            all(x[k] > max(max(x[split:k]), max(x[k+1:])) + 4.e-10 for x in signals),
            'difference_unresolved_peak')
    contributions = dict(zip(('distal', 'middle', 'proximal'), (x[k] for x in terms)))
    delta = peaks[1]['value'] - peaks[0]['value']
    strongest = max(contributions, key=lambda key: abs(contributions[key]))
    amount = contributions[strongest]
    rest = fsum(abs(x) for name, x in contributions.items() if name != strongest)
    dominant = strongest if delta*amount > 0. and abs(amount) > rest+8.e-10 else None
    return dict(peaks=peaks, difference=delta, contributions=contributions,
                dominant=dominant, max_residual=residual), signals, terms
