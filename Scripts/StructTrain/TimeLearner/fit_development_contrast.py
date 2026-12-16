"""Fit one direct-stem or shared-tip development case without reading test data.

Run python -m Scripts.StructTrain.TimeLearner.fit_development_contrast
with a JSON object on stdin. The returned request is a proposal, and must
pass the native preflight and the separate presentation budget.
"""
import json
import sys

from .common_contrast_training import fit_stem, train_dendritic


def propose(job):
    """Use four single shifts, one common advance and one early contrast."""
    center = tuple(job["center"])
    if len(center) != 4 or any(type(t) is not int for t in center):
        raise ValueError("four integer onsets required")
    singles = tuple(center[:i] + (center[i] + shift,) + center[i+1:]
                    for i in (1, 2) for shift in (-1, 1))
    early = tuple(job["early"])
    joint = (20, center[1] - 1, center[2] - 1, 520)
    controls = singles + (joint,)
    for packet in (center, early, *controls):
        if (len(packet) != 4 or any(type(t) is not int for t in packet)
                or packet[0] != 20 or packet[-1] != 520
                or any(b - a < 40 for a, b in zip(packet, packet[1:]))):
            raise ValueError("unresolved development packet")
    if len(set((center, early, *controls))) != 7:
        raise ValueError("distinct controls required")
    if job["method"] == "stem":
        gain, turn = job["gain"], job["turn_on"]
        delays, threshold = fit_stem(center, controls + (early,), gain, turn)
        return dict(center=center, source="stem", gain=gain, turn_on=turn,
                    delays=delays, threshold=threshold)
    if job["method"] != "tip":
        raise ValueError("expected stem or tip")
    from .dendr_region_design import Layout
    layout = Layout(**job["layout"])
    tip, threshold = train_dendritic(layout, center, early, controls, job["peak_tick"])
    return dict(ticks=center, length=layout.length, site=layout.site,
                resistance=layout.resistance, middle_scale=1 + layout.middle,
                distal_scale=1 + layout.distal, shared_resistance=tip,
                threshold=threshold)


if __name__ == "__main__":
    print(json.dumps(propose(json.load(sys.stdin)), allow_nan=False))
