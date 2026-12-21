"""Compare clocks of 14 isolated StageNN profiles with continuous recognition.

Run from the Nmsdk root. Optional directory contains check.py's out/head* folders.
"""
import argparse
import json
from pathlib import Path

from check import stages
from transfer import bits, fronts, response, truth


def check_stage(entry, directory):
    n = entry["sourceStage"]
    ref = entry["recorded"][0]
    # Five presentations of #61, 150 tests and one transition tick per stage.
    start = (n - 1) * (155 * 1334 + 1) + 5 * 1334 + 1
    results = {}
    for label, tick in [("isolated", 0), ("continuous", start)]:
        peak = response(ref["D"], ref["S"], start=tick).max(axis=1)
        results[label] = {
            "start": tick,
            "answers": bits(peak > 0.0115),
            "errors": int(((peak > 0.0115) != truth).sum()),
            "peaks": peak.tolist(),
            "fronts": fronts(tick).tolist(),
        }
    if directory:
        matches = list(directory.glob("head*/" + entry["name"] + "-1"))
        assert len(matches) == 1, matches
        [actual] = stages(matches[0])
        assert actual["graph"] == ref["D"] + ref["S"]
        assert actual["bits"] == results["isolated"]["answers"], n
    changed = [
        i + 1
        for i, (a, b) in enumerate(
            zip(results["isolated"]["answers"], results["continuous"]["answers"])
        )
        if a != b
    ]
    return {"stage": n, "changed": changed, **results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="directory with console output")
    parser.add_argument("--json", type=Path, help="write the full numerical comparison")
    args = parser.parse_args()
    path = Path("Bin/Configs/StructuralTraining/Catalog/catalog.json")
    data = json.loads(path.read_bytes())
    records = [
        check_stage(p, args.out) for p in data["projects"]
        if p["name"].startswith("replay-stage-")
    ]
    assert sorted(x["stage"] for x in records) == list(range(1, 15))
    changes = {r["stage"]: r["changed"] for r in records if r["changed"]}
    assert changes == {3: [130], 7: [84]}, changes
    if args.json:
        args.json.write_text(json.dumps(records, indent=2), encoding="utf-8")
    print("Different decisions by stage", changes)
    if args.out:
        print("Matched all 2100 isolated answers")


if __name__ == "__main__":
    main()
