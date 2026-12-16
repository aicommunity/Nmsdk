"""Check one input displacement for the short, direct-stem development model.

The caller supplies the known stem settings and establishes path symmetry.
A silent target trace alone cannot identify those settings. No negative
measurement enters the proposal. This does not certify other displacements.
"""
from dataclasses import dataclass
from typing import Iterable, Optional

from .axone_mean_threshold import ReceiverProposal, _TOL, _response, propose
from .axone_mean_timing import Sample
from .axone_stem_transfer import Transfer, check_transfer


@dataclass(frozen=True)
class ShiftDecision:
    transfer: Transfer
    proposal: Optional[ReceiverProposal]
    shifted_peak: Optional[float]
    margin: Optional[float]


def propose_for_shift(samples: Iterable[Sample], center: tuple[int, ...],
                      shift: tuple[int, int], *, initial: tuple[int, ...],
                      frequency: int, threshold: float, gain: float,
                      stem_threshold: float, archive_sha256: str) -> ShiftDecision:
    """Return a usable receiver proposal only for a resolved pair.

    Both initial delay elements on every path are 40 ticks. The first is
    adjustable. threshold is the initial receiver level, stem_threshold
    belongs to the active segment. The stem can rule out the pair without
    consuming samples. Otherwise validate the complete recorded window.
    """
    transfer = check_transfer(center, shift, gain=gain, threshold=stem_threshold,
                              archive_sha256=archive_sha256)
    if transfer.onset_changes is None or not any(transfer.onset_changes):
        return ShiftDecision(transfer, None, None, None)

    plan = propose(samples, initial=initial, frequency=frequency, threshold=threshold)
    starts = plan.arrivals.onsets
    if starts != tuple(t + 80 for t in transfer.original_edges[::2]):
        raise ValueError("receiver arrivals disagree with the specified stem")

    # Use every observed change, including effects on unshifted inputs.
    shifted = tuple(t + d for t, d in zip(starts, transfer.onset_changes))
    peak = max(_response(shifted, plan.arrivals.delays))
    margin = min(plan.peak - plan.threshold, plan.threshold - max(plan.early, peak))
    return ShiftDecision(transfer, plan if margin > _TOL else None, peak, margin)
