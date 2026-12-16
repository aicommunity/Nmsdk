"""Fit one direct active segment for the internal inputs of a development packet.

A timing collision cannot be repaired by the downstream delay elements.
Only when all four rises coincide for a one-tick displacement of an input
do we try a single interior point for this target. No negative measurement
or choice among several fitted settings is involved.
"""
from dataclasses import dataclass

from .axone_development_response import _WIDTH
from .axone_segment_bounds import Prefix, interior_trial
from .axone_stem_transfer import Transfer, check_transfer


@dataclass(frozen=True)
class StemFit:
    gain: float
    threshold: float
    changed: bool
    earlier: Transfer
    later: Transfer


def _edges(ticks):
    return tuple(edge for tick in ticks for edge in (tick, tick + _WIDTH))


def fit_second_onset(center: tuple[int, ...], *, gain: float,
                     threshold: float, archive_sha256: str) -> StemFit:
    """Retain the nominal settings or propose a replacement for this target.

    Keep both first-pulse edges and the second rise of the nominal target.
    A replacement must pass both adjacent shifts of that rise. Later rises
    may change as well. Inspect the returned transfers and use a fresh
    silent trace with propose_for_shift before accepting a receiver level.
    Nothing is installed, and other targets are outside this fit.
    """
    def transfers(g, t):
        rows = tuple(check_transfer(center, (step, 0), gain=g, threshold=t,
                                    archive_sha256=archive_sha256)
                     for step in (-1, 1))
        if any(row.onset_changes is None for row in rows):
            raise ValueError("four resolved excitations required on all three inputs")
        return rows

    earlier, later = transfers(gain, threshold)
    if all(row.status != "coincident" for row in (earlier, later)):
        return StemFit(gain, threshold, False, earlier, later)

    first, end, second = earlier.original_edges[:3]
    if end >= center[1] - 1 or second >= center[2] - 1:
        raise ValueError("second rise is not isolated from neighbouring inputs")
    histories = tuple(Prefix(_edges(ticks), (first, end, second + step))
                      for ticks, step in ((earlier.shifted, -1), (center, 0),
                                          (later.shifted, 1)))
    trial = interior_trial(histories, archive_sha256=archive_sha256)
    if trial is None:
        raise ValueError("no resolved interior for the three stem prefixes")
    before, after = transfers(*trial)
    if (before.original_edges[:3] != histories[1].required
            or before.shifted_edges[:3] != histories[0].required
            or after.shifted_edges[:3] != histories[2].required):
        raise ArithmeticError("fitted stem violates the requested prefixes")
    return StemFit(*trial, True, before, after)


def resolve_third_onset(fit: StemFit, *, archive_sha256: str) -> StemFit:
    """One constrained stem correction for a lost shift of pulse three.

    Only the shifted second rise is needed on the two inputs that move
    pulse two. Fixing their subsequent falls or rises can exclude valid
    points. On the other three inputs keep the common prefix and separate
    the third rises by one tick. The full transfers still need checking.
    """
    center = fit.earlier.center
    original = fit.earlier.original_edges
    if (fit.later.center != center or fit.later.original_edges != original
            or len(original) != 8 or original[3] >= center[2] - 1
            or original[4] + 1 >= center[3]):
        raise ValueError("unresolved prefix before third onset")
    prefixes = [Prefix(_edges(center), original[:5])]
    for row, direction in ((fit.earlier, -1), (fit.later, 1)):
        prefixes.append(Prefix(_edges(row.shifted), original[:2] + (original[2] + direction,)))
    for direction in (-1, 1):
        changed = (*center[:2], center[2] + direction, center[3])
        prefixes.append(Prefix(_edges(changed), original[:4] + (original[4] + direction,)))
    trial = interior_trial(tuple(prefixes), archive_sha256=archive_sha256)
    if trial is None:
        raise ValueError("no resolved interior for the five stem prefixes")
    gain, threshold = trial
    rows = tuple(check_transfer(center, (step, 0), gain=gain, threshold=threshold,
                                archive_sha256=archive_sha256) for step in (-1, 1))
    if any(not row.onset_changes or row.onset_changes[1] != step
           for step, row in zip((-1, 1), rows)):
        raise ValueError("second onset lost after stem correction")
    return StemFit(gain, threshold, True, *rows)
