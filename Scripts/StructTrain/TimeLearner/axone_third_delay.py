"""Optional one-step delay correction for the direct-stem development model.

Use a single silent trace and the same authenticated request as packet.design.
The local level describes four single-input shifts only. No calibration or
independent responses enter this calculation.
"""
from dataclasses import dataclass, replace
from math import fsum
from typing import Iterable

from .axone_mean_arrivals import ArrivalProposal, _advance, infer_arrivals, infer_history
from .axone_mean_threshold import ReceiverProposal, SHIFTS, _TOL, _midpoint, _response
from .axone_mean_timing import Sample
from .axone_packet_design import PacketDesign, _check_request, prepare


def _step(minus, plus):
    """Round the vertex of the peak parabola using losses at -1 and +1.

    Each peak may be uncertain by _TOL. With one negative loss, an offset
    below 1.5 ticks requires the positive loss to exceed twice the absolute
    negative loss. The worst error on that comparison is six tolerances.
    """
    if min(minus, plus) >= -2 * _TOL or max(minus, plus) + 2 * min(minus, plus) <= 6 * _TOL:
        raise ValueError("no resolved single-tick correction")
    return 1 if plus < 0 else -1


def _predict(arrivals):
    target = _response(arrivals.onsets, arrivals.delays)
    peaks = []
    for index, direction in SHIFTS:
        starts = list(arrivals.onsets)
        starts[index] += direction
        peaks.append(max(_response(starts, arrivals.delays)))
    return target, max(target), max(target[:arrivals.onsets[-1]]), tuple(peaks)


@dataclass(frozen=True)
class ReceiverStep:
    """Local estimate before the full-window and stem checks. No threshold."""
    initial: ArrivalProposal
    delays: tuple[int, ...]
    peak: float
    neighbours: tuple[float, ...]


def _adjust(delays, peak, neighbours, allow_second):
    second = peak - max(neighbours[:2]) <= 2 * _TOL
    third = peak - max(neighbours[2:]) <= 2 * _TOL
    if second and not allow_second:
        raise ValueError("early peak or second onset not separated")
    if second and third:
        raise ValueError("two unresolved internal onsets")
    if not (second or third):
        return delays
    branch = 1 if second else 2
    minus, plus = neighbours[:2] if second else neighbours[2:]
    updated = list(delays)
    updated[branch] += _step(peak - minus, peak - plus)
    if not 40 <= updated[branch] <= 12000:
        raise ValueError("second delay out of bounds" if second else "third delay out of bounds")
    return tuple(updated)


def _local_peak(history, index=None, offset=0):
    starts = list(history.proposal.onsets)
    states = [(s.transmitter, s.dendrite, s.soma) for s in history.before]
    if index is not None:
        starts[index] += offset
        # Replay from the preceding pulse, including the silent intervals.
        # A shift also changes the state before every subsequent excitation.
        for j in range(index, len(starts)):
            state = states[j-1]
            for k in range(starts[j] - starts[j-1]):
                state = _advance(*state, int(k < 20))
            states[j] = state

    # The unshifted isolated pulse peaks at age 25. Include two outer
    # samples to detect maxima outside or on the edge of the local window.
    traces = []
    for j, state in enumerate(states):
        delta = offset if j == index else 0
        values = []
        for k in range(28 - delta):
            state = _advance(*state, int(k < 20))
            if k + delta >= 23:
                values.append(state[2])
        traces.append(values)
    mean = [fsum(row) / 4. for row in zip(*traces)]
    peak = max(mean)
    if peak - max(mean[0], mean[-1]) <= 2 * _TOL:
        raise ValueError("unresolved local peak")
    return peak


def infer_step(samples: Iterable[Sample]) -> ReceiverStep:
    """Propose at most one delay change from a silent receiver mean alone.

    Requires four known identical paths from rest at 20 kHz with equal
    initial delays of 40 ticks per element and unit threshold. A local
    peak need not be the global one. Use design with require_local=True
    to check the proposal before assigning a threshold.
    """
    a, peak, neighbours = _local_prediction(samples)
    return ReceiverStep(a, _adjust(a.delays, peak, neighbours, True), peak, neighbours)


def _local_prediction(samples):
    """Measure separate onset effects before choosing a correction rule."""
    history = infer_history(samples, initial=(40,) * 4, frequency=20000, threshold=1.)
    a = history.proposal
    if min(y - x for x, y in zip(a.onsets, a.onsets[1:])) <= 28:
        raise ValueError("overlapping local response windows")
    if a.onsets[-1] + max(a.delays) - 40 + 27 > 30000:
        raise ValueError("truncated local response")
    peak = _local_peak(history)
    neighbours = tuple(_local_peak(history, j, s) for j, s in SHIFTS)
    return a, peak, neighbours


def design(samples: Iterable[Sample], center: tuple[int, ...], *, request: dict,
           gain: float, stem_threshold: float, archive_sha256: str,
           resolve_internal: bool = False, require_local: bool = False) -> PacketDesign:
    """Preserve the alignment or adjust one delay once.

    By default only the third delay can change. Use resolve_internal
    both here and in prepare to allow either internal delay and the
    five-prefix stem correction before recording. With require_local, the
    receiver-only proposal must agree with the complete initial prediction.

    A shift of a single terminal onset suggests the direction only. The new
    delay acts on every pulse of that branch. Check both separate shifts and
    those propagated by the common segment at the same fixed level.
    """
    if type(require_local) is not bool:
        raise ValueError("require_local must be boolean")
    trial = prepare(center, gain=gain, stem_threshold=stem_threshold,
                    archive_sha256=archive_sha256, resolve_internal=resolve_internal)
    _check_request(trial.request(), request)
    local = infer_step(samples) if require_local else None
    a = local.initial if local else infer_arrivals(samples, initial=(40,) * 4, frequency=20000, threshold=1.)
    if tuple(t + 80 for t in trial.transfers[0].original_edges[::2]) != a.onsets:
        raise ValueError("receiver and stem disagree")

    target, peak, early, neighbours = _predict(a)
    if peak - early <= 2 * _TOL:
        raise ValueError("early peak or second onset not separated")
    updated = _adjust(a.delays, peak, neighbours, resolve_internal)
    if local and (local.delays != updated or abs(local.peak - peak) > _TOL
                  or any(abs(x - y) > _TOL for x, y in zip(local.neighbours, neighbours))):
        raise ValueError("receiver step disagrees with full response")
    if updated != a.delays:
        a = replace(a, delays=updated)
        target, peak, early, neighbours = _predict(a)

    level = _midpoint(peak, early, neighbours)
    crossing = next(t for t, value in enumerate(target) if value >= level)
    receiver = ReceiverProposal(a, target.index(peak), peak, early, neighbours, level, crossing)
    transferred = []
    for transfer in trial.transfers:
        starts = tuple(k + d for k, d in zip(a.onsets, transfer.onset_changes))
        transferred.append(max(_response(starts, a.delays)))
    margin = min(peak - level, level - max(early, *transferred))
    if margin <= _TOL:
        raise ValueError("insufficient separation after stem transfer")
    return PacketDesign(trial, receiver, tuple(transferred), margin)
