"""Regression test for the last sample, including the switch to a new epoch."""

import json
import shutil
import sys

from check import base, run, work


def test(label):
    measurements = []

    def compact(rows):
        return [{"bits": s["bits"], "graph": s["graph"]} for s in rows]

    for mode, seconds in [("iris-mean", 2.1), ("epoch-51-61", 10.2)]:
        src = base / mode
        # Keep the order of the two test objects across all file endings.
        rows = (src / "input_data.txt").read_bytes().splitlines()
        for kind, suffix in [
            ("plain", b""),
            ("trailing", b"\r\n \t\r\n"),
            ("short", b"\n0.1 0.1"),
        ]:
            key = mode + "-" + kind
            dest = work / "filetest" / key
            if not dest.exists():
                shutil.copytree(src, dest)
                (dest / "input_data.txt").write_bytes(
                    rows[50] + b"\r\n" + rows[101] + suffix
                )
            result = run(label, key, seconds, save=False, src=dest)
            measurements.append(
                {
                    "mode": mode,
                    "kind": kind,
                    "exe": result["sha"],
                    "seconds": seconds,
                    "stages": compact(result["stages"]),
                }
            )
    path = work / (label + "-protocol.json")
    path.write_text(json.dumps(measurements, indent=2))
    if label != "head":
        previous = json.loads((work / "head-protocol.json").read_bytes())
        for i in [0, 3]:
            before = compact(previous[i]["stages"])
            assert (
                len(before[0]["bits"]) == 2
                and len(previous[i + 1]["stages"][0]["bits"]) == 3
            )
            if i == 3:
                assert len(before) >= 2 and len(before[1]["bits"]) == 2
            for record in measurements[i : i + 3]:
                assert record["stages"] == before, (record, before)
    print(label, "OK", flush=True)


def mean_with_separator(label):
    src = base.parent / "StructuralTraining/Catalog/Profiles/Mean2022"
    dest = work / "filetest" / "mean-with-separator"
    if not dest.exists():
        shutil.copytree(src, dest)
        with (dest / "input_data.txt").open("ab") as stream:
            stream.write(b"\r\n")
    result = run(label, "trailing-mean", 101, src=dest)
    from inverse import mean

    assert result["stages"][0]["bits"] == mean()["bits"]


if __name__ == "__main__":
    test(sys.argv[1])
    if "--full" in sys.argv:
        mean_with_separator(sys.argv[1])
