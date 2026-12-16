"""Check a specified input displacement before fitting a receiver threshold.

Scope: the short, direct-stem development fixture at 20 kHz. From the
active stem to each pulse-mode synapse there are only two fixed delays.
They translate both edges, so a change of onset at the stem reaches every
terminal unchanged. High durations alone cannot change excitation here.
"""
from dataclasses import dataclass
from typing import Optional

from .axone_development_response import ARCHIVE_SHA256, _WIDTH, _active


@dataclass(frozen=True)
class Transfer:
    """Edges alternate between a rise and the first subsequent low tick."""

    center: tuple[int, ...]
    shifted: tuple[int, ...]
    original_edges: tuple[int, ...]
    shifted_edges: tuple[int, ...]
    status: str
    onset_changes: Optional[tuple[int, ...]]

    @property
    def preserves_shift(self) -> bool:
        """Only an exact transfer justifies the corresponding timing assumption."""
        return self.status == "transferred"


def _packet(ticks):
    if (type(ticks) is not tuple or len(ticks) != 4
            or any(type(t) is not int for t in ticks)
            or ticks[0] != 20 or ticks[-1] != 520
            or any(b - a < 40 for a, b in zip(ticks, ticks[1:]))):
        raise ValueError("four ordered development pulse ticks required")


def _compare(center, shifted, original, changed):
    if min(len(original), len(changed)) < 8:
        return Transfer(center, shifted, original, changed, "missing", None)
    if max(len(original), len(changed)) > 8:
        return Transfer(center, shifted, original, changed, "extra", None)
    starts = original[::2], changed[::2]
    if any(b - a <= _WIDTH for line in starts for a, b in zip(line, line[1:])):
        return Transfer(center, shifted, original, changed, "unresolved", None)

    requested = tuple(b - a for a, b in zip(center, shifted))
    observed = tuple(b - a for a, b in zip(*starts))
    if not any(observed):
        status = "coincident"
    elif observed == requested:
        status = "transferred"
    elif any(x == 0 and y != 0 for x, y in zip(requested, observed)):
        status = "coupled"
    else:
        status = "distorted"
    return Transfer(center, shifted, original, changed, status, observed)


def _validate(center, gain, threshold, archive_sha256):
    if archive_sha256 != ARCHIVE_SHA256:
        raise ValueError("A29 development profile required")
    if (type(gain) not in (int, float) or not 1.6 <= gain <= 2.4
            or type(threshold) not in (int, float) or not .016 <= threshold <= .024):
        raise ValueError("unsupported stem settings")
    _packet(center)


def _edges(ticks, gain, threshold):
    source = tuple(edge for tick in ticks for edge in (tick, tick + _WIDTH))
    return _active(source, gain=gain, threshold=threshold)


def check_transfer(center: tuple[int, ...], shift: tuple[int, int], *,
                   gain: float, threshold: float, archive_sha256: str) -> Transfer:
    """Compare two responses from rest, before computing the receiving threshold.

    shift gives the signed changes in ticks of the second and third inputs.
    As in the development fixture, move one or both by a single tick in
    one direction. threshold belongs to the common active segment.
    This checks timing only for the supplied displacement. A transferred
    shift alone does not establish a positive receiver threshold interval.
    """
    _validate(center, gain, threshold, archive_sha256)
    if (type(shift) is not tuple or len(shift) != 2
            or any(type(x) is not int or abs(x) > 1 for x in shift)
            or not any(shift) or shift[0] * shift[1] < 0):
        raise ValueError("one-tick internal shift required")
    shifted = (center[0], center[1] + shift[0], center[2] + shift[1], center[3])
    _packet(shifted)
    return _compare(center, shifted, _edges(center, gain, threshold),
                    _edges(shifted, gain, threshold))


def compensate_third(center: tuple[int, ...], singles: tuple[Transfer, ...], *,
                     gain: float, threshold: float, archive_sha256: str) -> Optional[Transfer]:
    """Counter a one-tick onset change induced by moving only input two.

    Use the two existing trials in order (-1, +1). Refuse ambiguous
    coupling. Only the additional packet is new. Its transfer is measured
    by the stem model, never inferred by adding individual changes.
    """
    _validate(center, gain, threshold, archive_sha256)
    if len(singles) != 2:
        raise ValueError("two second-input transfers required")
    original = _edges(center, gain, threshold)
    candidate = None
    for step, single in zip((-1, 1), singles):
        shifted = (20, center[1] + step, center[2], 520)
        _packet(shifted)
        expected = _compare(center, shifted, original, _edges(shifted, gain, threshold))
        if single != expected or not single.onset_changes or not any(single.onset_changes):
            raise ValueError("inconsistent second-input transfer")
        third = single.onset_changes[2]
        if not third:
            continue
        if abs(third) != 1 or single.onset_changes != (0, step, third, 0):
            raise ValueError("unsupported coupling")
        if candidate is not None:
            raise ValueError("ambiguous coupling")
        candidate = (20, shifted[1], center[2] - third, 520)
    if candidate is None:
        return None
    _packet(candidate)
    return _compare(center, candidate, original, _edges(candidate, gain, threshold))
