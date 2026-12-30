"""Replay U05 fixed-topology growth from isolated probe responses at 20 kHz."""
from functools import cache
from operator import index

from equations import soma_response


PULSE = bytes(20) + bytes([1])*20 + bytes(1560)


@cache
def _probe(lag, length, contacts, delay):
    # A relay shifts the complete response from rest. Keep the first maximum
    # within the 1600-tick recording, returning lag minus its observed tick.
    wave = soma_response(PULSE, length, contacts)[:len(PULSE)-delay]
    tick = int(wave.argmax())
    return lag-(tick+delay), float(wave[tick])


def _clip(value, low, high):
    return max(low, min(value, high))


@cache
def _track(mode, lag):
    # The first zero-lag path is fixed in every mode. Under the synchronous
    # probe, all paths with this lag and mode therefore follow the same edits.
    relay = mode in "AH"
    length = 1+(lag+2)//4 if mode in "FRB" else 1
    current = length, 1, int(relay)
    ref, height = _probe(0, 1, 1, int(relay))
    best_cost = float("inf")
    tried, steps = set(), []
    for probe in range(1, 21):
        tried.add(current)
        length, contacts, delay = current
        residual, peak = _probe(lag, *current)
        error = residual-ref
        miss = max(0, abs(error)-(0 if relay else 2))
        ratio = peak/height
        amplitude = abs(1.-ratio)
        cost = miss+amplitude/(1.+amplitude)
        improved = cost < best_cost
        if improved:
            best_cost, best = cost, current

        # C and B keep the initial unit or calculated length respectively.
        # C reaches the reference height immediately, so no contact is added.
        if mode in "IF" or lag == 0:
            reason = "fixed"
        elif probe == 20:
            reason = "budget"
        elif miss and mode not in "CB":
            sign = 1 if error > 0 else -1
            if mode == "H":
                new = _clip(length+sign*min(8, abs(error)//8), 1, 144)
                rest = error-4*(new-length)
                delay = _clip(delay+_clip(rest, -32, 32), 1, 641)
                length = new
            elif mode == "A":
                delay = _clip(delay+_clip(error, -64, 64), 1, 641)
            else:
                length = _clip(length+sign*min(16, (abs(error)+2)//4), 1, 144)
            reason = None
        elif mode not in "SRHCB":
            reason = "aligned"
        elif not improved:
            reason = "no_gain"
        elif ratio >= 1.:
            reason = "crossing"
        elif contacts == 8:
            reason = "limit"
        else:
            contacts += 1
            reason = None

        proposal = length, contacts, delay
        if reason is None and proposal in tried:
            reason = "limit" if proposal == current else "cycle"
        if reason is not None:
            return (*steps, best), reason
        steps.append(proposal)
        current = proposal


def grow(mode, lines):
    """Return final paths, states after each Adjust and one stop reason per path."""
    if not isinstance(mode, str) or len(mode) != 1 or mode not in "IFDSRAHCB":
        raise ValueError("unknown growth mode")
    events = []
    for address, ticks in sorted(lines.items()):
        address = index(address)
        if address < 0:
            raise ValueError("negative input address")
        previous = -21
        for tick in map(index, ticks):
            if tick <= previous+20:
                raise ValueError("negative, touching or overlapping pulses")
            events.append((address, tick))
            previous = tick
    if not events:
        raise ValueError("silent target")
    last = max(t for _, t in events)
    paths = [(a, last-t) for a, t in events]
    if any(lag > 572 for _, lag in paths):
        raise ValueError("lag outside U05 profile")
    tracks, reasons = zip(*(_track(mode, lag) for _, lag in paths))
    # Finished paths hold their best observed state while other paths grow.
    steps = [[(a, lag, *track[min(i, len(track)-1)])
              for (a, lag), track in zip(paths, tracks, strict=True)]
             for i in range(max(map(len, tracks)))]
    return steps[-1].copy(), steps, list(reasons)
