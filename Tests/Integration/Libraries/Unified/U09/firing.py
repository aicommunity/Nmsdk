"""U09.04. Consecutive responses of the frozen U06 N graph, from rest at tick 0.

The U05Independent20kHzV01 profile has no LT membrane. Only somas have
LTZone feedback, and their local synapses are undriven. The dendritic and
axonal time courses are thus exactly those of physical.predict. At the soma
we can propagate the difference from the no-feedback solution: the excitatory
channel has a constant time constant, and the unforced inhibitory channel
would stay at +1. Both corrections are identical at all soma sites and
survive averaging with coefficient one.
"""
from operator import index

import numpy as np

from equations import HZ, TICKS, WIDTH
from physical import NO, predict


def from_prediction(potential, theta):
    """Return voltage and binary output, retaining state across the whole record."""
    theta = float(theta)
    v = np.array(potential, dtype=np.float64, copy=True)
    if HZ != 20000 or TICKS != 1600 or WIDTH != 20 or v.shape != (TICKS,):
        raise ValueError("expected U05 20 kHz profile and one 1600-tick trace")
    if not 0. < theta <= 1. or not np.isfinite(v).all():
        raise ValueError("invalid threshold or potential")
    output = np.zeros(TICKS, dtype=np.int8)
    crossings = np.flatnonzero(v >= theta)
    if not crossings.size:
        return v, output

    # NPulseNeuron computes the soma before LTZone. Within a soma the
    # channels run before NPulseMembrane::ACalculate2 latches feedback.
    # Therefore channels at k use the output *level* at k-2.
    previous = older = False
    exc = inh = 0.
    start = int(crossings[0])
    for k, baseline in enumerate(v[start:].tolist(), start):
        feedback = 2. if older else 0.
        # NPulseChannel::ACalculate2, G=0. At 25 pF the ordinary RC times
        # are 5 and 50 ticks. Both FBResistance values are 10 Mohm (5 ticks).
        exc += (-feedback - exc) / 5.
        inh += (-feedback - inh) / (5. if older else 50.)
        value = baseline + exc + inh
        v[k] = value
        # NPulseLTZoneThreshold switches on at >= theta and off only at < 0.
        high = value >= theta or (previous and value >= 0.)
        output[k] = high
        older, previous = previous, high
    return v, output


def trace(graph, lines, theta):
    """One continuous record. Each address supplies its entire train to every path."""
    paths, edit = graph
    if tuple(edit) != NO or not paths or any(
            length != 1 or contacts != 1 or not 1 <= delay <= 641
            for _, _, length, contacts, delay in paths):
        raise ValueError("expected a frozen U06 N graph with one segment and contact per path")
    data = {}
    for address, events in lines.items():
        times = tuple(map(index, events))
        if (times and (times[0] < 0 or times[-1]+WIDTH >= TICKS)) or any(
                y-x <= WIDTH for x, y in zip(times, times[1:])):
            raise ValueError(f"invalid U06 pulse train at address {address}")
        data[address] = times
    return from_prediction(predict(graph, data), theta)


def spikes(graph, lines, theta) -> list[int]:
    """Zero-based rising-edge ticks only. A silent recording returns an empty list."""
    _, output = trace(graph, lines, theta)
    return np.flatnonzero(np.diff(output, prepend=0) > 0).tolist()
