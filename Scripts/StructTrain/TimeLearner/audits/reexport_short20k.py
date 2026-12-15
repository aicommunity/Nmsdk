"""Reproduce the two short20k cold jobs after the NPSynapse schema change.

Run as a module. Supply the archived preflight job, two fresh receiver-kernel
directories (before and after integration), and a new output directory. The
new job contains the actual unmodified current export. Native preflight and
numerical admission must still run against it before any model calculation.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from ..model_identity import canonical_model_sha256 as digest
from ..native_evidence import require


# This audit does not migrate checkpoints or assign a new identity to old XML.
CASES = {
    "5f04ac32bdb67054cd6c73f4e387074a7ebe4e056933fff17f05c9a24e7fc0ba": ("independent", 16),
    "d1fde5a2b27ecbb7d9e0b32cdd84fc4a28109341ca099f987f866799691343e1": ("branch", 4),
}
KEY = "UseClippedInhibition"
OFF = {"binding": False, "mask": "257", "data": {"type": "boolean", "value": False}}


def checked(path):
    item = json.loads(path.read_bytes())
    require(digest({k: v for k, v in item.items() if k != "sha256"}) == item["sha256"],
            f"invalid semantic digest: {path}")
    return item


def semantic_view(archive, topology, current):
    """Check all hashes before isolating the sole admitted graph difference."""
    view = copy.deepcopy(archive)
    view.pop("sha256")
    require(view["dynamic_checkpoint"] is False, "cold profiles only")
    synapses = {"NPSynapse", "NPSynapseBio"}
    synapses.update(f"AxoneReceiverKernel_{topology}_c25pf_Body_{kind}Synapse"
                    for kind in ("Exc", "Inh"))
    changes = {}
    snapshots = [("graph", view["graph"])]
    snapshots.extend((item["name"], item["snapshot"]) for item in view["class_definitions"])
    for name, snapshot in snapshots:
        xml = snapshot.pop("native_xml").encode("utf-8")
        require(hashlib.sha256(xml).hexdigest() == snapshot.pop("native_xml_sha256"),
                f"XML digest: {name}")
        identity = snapshot["identity"]
        model = identity["model"]
        require(identity["valid"] is True and digest(model) == identity.pop("sha256"),
                f"model digest: {name}")
        for i, node in enumerate(model["nodes"]):
            props = node["parameters"]
            if current and node["class"] in synapses:
                require(KEY in props and digest(props[KEY]) == digest(OFF),
                        f"unexpected inhibition at {name}/{i}")
                del props[KEY]
                changes.setdefault(name, []).append(i)
            else:
                require(KEY not in props, f"unexpected property at {name}/{i}")
    return digest(view), changes


def derive(original, before, after):
    job = checked(original)
    old = job.pop("sha256")
    require(old in CASES, "not a selected historical job")
    topology, count = CASES[old]
    source, = job["profile_archives"]
    require(digest({k: v for k, v in source.items() if k != "sha256"}) == source["sha256"],
            "invalid embedded profile")
    baseline, current = [checked(path / "receiver-archive.json") for path in (before, after)]
    expected, _ = semantic_view(source, topology, False)
    previous, _ = semantic_view(baseline, topology, False)
    candidate, changes = semantic_view(current, topology, True)
    require(expected == previous == candidate, "other profile differences")
    require(len(changes["graph"]) == count, "unexpected synapse count")
    pulses = [(path / "single-pulse.csv").read_bytes() for path in (before, after)]
    require(pulses[0] == pulses[1] and len(pulses[0].splitlines()) == 8002,
            "single-pulse control missing or different")
    job["profile_archives"] = [current]
    job["sha256"] = digest(job)
    return job, dict(old=old, new=job["sha256"], original_archive=source["sha256"],
                     baseline_archive=baseline["sha256"], new_archive=current["sha256"],
                     single_pulse=hashlib.sha256(pulses[0]).hexdigest(),
                     property=KEY, added=OFF, changed_nodes=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("job", "before", "after", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    job, lineage = derive(args.job, args.before, args.after)
    args.destination.mkdir(parents=True, exist_ok=False)
    for name, data in [("job", job), ("lineage", lineage)]:
        with (args.destination / (name + ".json")).open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    main()
