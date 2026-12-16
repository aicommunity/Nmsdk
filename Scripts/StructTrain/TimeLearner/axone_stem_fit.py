"""Fit one direct active segment for the second input of a development packet.

A timing collision cannot be repaired by the downstream delay elements.
Only when all four rises coincide for a one-tick displacement of input 2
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
