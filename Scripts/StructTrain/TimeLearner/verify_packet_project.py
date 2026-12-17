"""Audit an ordinary saved Packet25 project, including a cold replay if provided.

Run on the experiment host. Does not launch the solver or change the project.
"""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET


# Response ticks from D300, A245, D310 and A249. D300 used the earlier
# 105-section solution. Packet62/65 choose 106. Packet65 independently
# measured the two limiting voltages on the latter physical graph.
C3_BRANCH_LOW = .1490545033519345   # [20,106,304,520]
C3_BRANCH_HIGH = .14963142148825248  # [20,97,302,520]
REFERENCE = {
    "C3-D": ([20, 97, 302, 520], (C3_BRANCH_LOW + C3_BRANCH_HIGH) / 2, 543),
    "C3-A": ([20, 97, 302, 520], .05702423799705196, 630),
    "C5-D": ([20, 191, 435, 520], .14125173899597104, 544),
    "C5-A": ([20, 191, 435, 520], .05713436915229732, 637),
    "C6-D": ([20, 195, 434, 520], .1407545713711973, 544),
    "C6-A": ([20, 195, 434, 520], .05686419875045384, 637),
    "C7-D": ([20, 139, 287, 520], .14964078605459086, 544),
    "C7-A": ([20, 139, 287, 520], .05705139109172534, 630),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def properties(path):
    learner = ET.parse(path / "Parameters_00.xml").find("./Model/Components/Learner")
    require(learner is not None, "missing Learner")
    row = {e.tag: e.text or "" for e in learner.find("Parameters")}
    row["class"] = learner.attrib["Class"]
    return row


def verify(sample, trained, replay=None):
    target, threshold, tick = REFERENCE[sample.name]
    src = properties(sample)
    require(src["IsNeedToTrain"] == src["PacketMode"] == "1", "sample must train")
    require(not src.get("PacketModel"), "sample contains prior model")
    require(json.loads(src["PacketTarget"]) == target, "wrong target")
    require(src["class"] == ("NNeuronTimeLearnerBranch" if sample.name.endswith("D")
                              else "NNeuronAxoneTimeLearner"), "wrong class")
    if sample.name.startswith("C7-"):
        for key, digest in (
            ("PacketCalibration", "92d329a400643d40e72c7c274ab774fb470fa0a0fdbd72394315b605e510e700"),
            ("PacketInputs", "4d34dd30aab6d031f4dedbd85e3147c90f96df12bc58332533a9b7376ae0b372"),
        ):
            require(hashlib.sha256(src[key].encode()).hexdigest() == digest, "changed C7 " + key)
    if sample.name.startswith("C6-"):
        # The distributed replay joins the three original blocks in sealed order.
        for key, digest in (
            ("PacketCalibration", "96ad088578c0f05c7be3b17494d0d8a46cac57bd07db79bfb1e504d9717dd9c8"),
            ("PacketInputs", "ee485626eaee9bb420d6cdfb151826147bd7c6999ad990308ea506e16aefb18d"),
        ):
            require(hashlib.sha256(src[key].encode()).hexdigest() == digest, "changed C6 " + key)
    calibration = {tuple(x) for x in json.loads(src["PacketCalibration"])}
    panel = [tuple(x) for x in json.loads(src["PacketInputs"])]
    require(len(calibration) == 16 and len(set(panel)) == len(panel) == 33,
            "incomplete panels")
    require(tuple(target) in panel and calibration.isdisjoint(panel), "panels overlap")
    expected = [[tick] if list(x) == target else [] for x in panel]
    frozen = None
    for path, count in [(trained, 84), (replay, 33)]:
        if path is None:
            continue
        row = properties(path)
        for key in ["class", "PacketMode", "PacketTarget", "PacketInputs", "PacketCalibration"]:
            require(row[key] == src[key], "changed " + key)
        require(row["PacketPhase"] == "Done" and not row["PacketError"], str(path))
        require(row["IsNeedToTrain"] == "0", "training flag still set")
        require(int(row["PacketWindows"]) == count, "incorrect window count")
        require(json.loads(row["PacketResponses"]) == expected, "response mismatch")
        require(int(row["PacketSpikes"]) == 1, "wrong spike count")
        model = json.loads(row["PacketModel"])
        require(model["confirmed_tick"] == tick, "confirmation mismatch")
        lower = max(model["early_max"], model["foil_max"])
        upper = model["late_max"]
        if sample.name == "C3-D":
            require(abs(lower - C3_BRANCH_LOW) < 1e-12 and abs(upper - C3_BRANCH_HIGH) < 1e-12,
                    "C3-D independent voltage check")
        require(lower < threshold < upper, "no gap")
        require(model["threshold"] == (lower + upper) / 2, "wrong midpoint")
        require(abs(model["threshold"] - threshold) < 1e-12, "threshold regression")
        require(frozen is None or frozen == model, "cold model changed")
        frozen = model
    return dict(case=sample.name, threshold=frozen["threshold"], lower=lower, upper=upper,
                delta=frozen["threshold"] - threshold, target_tick=tick, negatives=32,
                false_positives=0, calibration_windows=51, recognition_windows=33,
                responses=expected, model=frozen, replay=replay is not None,
                inputs_sha256=hashlib.sha256(src["PacketInputs"].encode()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path)
    parser.add_argument("trained", type=Path)
    parser.add_argument("replay", type=Path, nargs="?")
    print(json.dumps(verify(**vars(parser.parse_args())), indent=2, allow_nan=False))
