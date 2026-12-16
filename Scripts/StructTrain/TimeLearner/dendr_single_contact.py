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


def propose(initial, ticks, *, map_tasks=map) -> SingleContact:
    """One bounded regional fit with at most one amplitude correction."""
    packets = region._packets(ticks)
    signal = dict(frequency=20000, samples=[[i / 20000., u]
                                           for i, u in enumerate(region._signal(ticks))])
    design, nominal = region.cold.propose(
        initial, signal, min_resistance=8600000, max_length=512, max_contacts=128,
        tolerance=region._AMP, correct_timing=True)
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
    point, linear, isolated, _ = region._two_regions(rows, anchor, tick, isolated, reference)
    middle, distal, gain = point
    selected = replace(start, middle=middle, distal=distal,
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
