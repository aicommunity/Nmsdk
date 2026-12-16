"""Reader-side check for a shared dendrite fitted after the common draw.

The original allocation commits to the history available at draw time.
Freeze the additional development history before releasing the training
packet. Only the reader with a successful calibration may run this check.
Do not pass a design, a history or a test example to the fitter.
"""
from . import common_temporal_comparison as common
from . import dendr_region_design as region


def _keys(rows):
    # As in Design.verify, older signals may use shorter pulse spacings.
    return tuple(sorted({p.identities(historical=True) for p in rows}))


def history_digest(rows):
    """Commit to all additional development inputs, ignoring order and repeats."""
    keys = _keys(rows)
    common.require(keys, 'empty additional history')
    return common.digest(keys)


def confirm_independence(design, fingerprint, excluded, trained, fitted,
                         reference, candidate, confirmation, *,
                         admission_sha, development, development_sha):
    """Return only the matched calibration ID or fail without identifying a foil.

    Recheck the original admission first. The new exclusions apply to the
    independent panel only. Calibration is allowed to contain internal probes.
    Never redraw, omit or replace any example on failure.
    """
    extra = _keys(development)
    common.require(extra and common.digest(extra) == development_sha,
                   'additional history mismatch')
    result = common.calibrate(design, fingerprint, excluded, trained, fitted,
                              reference, candidate, confirmation)
    common.require(common.digest(result) == admission_sha, 'unconfirmed calibration')

    ticks = design.target.ticks
    probes = region._packets(ticks)[1:] + (region._prefix_probe(ticks),)
    derived = _keys(common.packet(t) for t in probes)
    common.require(len(derived) == 5, 'incomplete shared dendrite probes')
    # Compare interval encoding, actual edges and relative edges separately.
    banned = [set(), set(), set()]
    for row in extra + derived:
        for index, key in zip(banned, row):
            index.add(key)
    overlap = False
    for p in design.test:
        if p != design.target:
            for index, key in zip(banned, p.identities()):
                overlap |= key in index
    common.require(not overlap, 'independent input already used')
    return admission_sha
