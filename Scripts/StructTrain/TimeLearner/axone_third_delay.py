"""Optional one-step delay correction for the direct-stem development model.

Use a single silent trace and the same authenticated request as packet.design.
The local level describes four single-input shifts only. No calibration or
independent responses enter this calculation.
"""
from dataclasses import replace
from typing import Iterable

from .axone_mean_arrivals import infer_arrivals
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


def design(samples: Iterable[Sample], center: tuple[int, ...], *, request: dict,
           gain: float, stem_threshold: float, archive_sha256: str) -> PacketDesign:
    """Preserve a resolved alignment or correct the third delay exactly once.

    A shift of a single terminal onset suggests the direction only. The new
    delay acts on every pulse of that branch. Check both separate shifts and
    those propagated by the common segment at the same fixed level.
    """
    trial = prepare(center, gain=gain, stem_threshold=stem_threshold,
                    archive_sha256=archive_sha256)
    _check_request(trial.request(), request)
    a = infer_arrivals(samples, initial=(40,) * 4, frequency=20000, threshold=1.)
    if tuple(t + 80 for t in trial.transfers[0].original_edges[::2]) != a.onsets:
        raise ValueError("receiver and stem disagree")

    target, peak, early, neighbours = _predict(a)
    if peak - max(early, *neighbours[:2]) <= 2 * _TOL:
        raise ValueError("early peak or second onset not separated")
    if peak - max(neighbours[2:]) <= 2 * _TOL:
        step = _step(peak - neighbours[2], peak - neighbours[3])
        delay = a.delays[2] + step
        if not 40 <= delay <= 12000:
            raise ValueError("third delay out of bounds")
        a = replace(a, delays=(*a.delays[:2], delay, a.delays[3]))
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
