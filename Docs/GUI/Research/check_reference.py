"""Independent check of the exported Fig5 series-reference GUI fixture at 8 kHz."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct


def load(path):
    return json.loads(path.read_bytes())


def samples(folder, stem, name):
    header = load(folder / (stem + ".json"))
    fields = header["columns"]
    assert fields[:2] == ["t0", "t1"] and header["hz"] == 8000 and fields.count(name) == 1
    channel = fields.index(name)
    data = (folder / (stem + ".bin")).read_bytes()
    rows = struct.iter_unpack("<" + "d" * len(fields), data)
    return [(row[1], row[channel]) for row in rows]


def check(root):
    results = []
    for copy in ("two-references", "legacy"):
        path = root / copy
        meta = load(path / "experiment.json")
        series = meta["series"]
        assert series["start"] == 0 and series["end"] == 0.16 and series["metric"] == 7
        assert series["channel"] == series["reference"] == "CSNM.Output[0]"
        points = series["points"]
        assert len(points) == 3 and all(p.get("done") for p in points), path
        assert [p["x"] for p in points] == [0.06, 0.015, 0.09]
        assert len({p["runId"] for p in points}) == len(points)
        anchor = (path / "reference.bin").read_bytes()
        original = load(path / "reference.json")["traceId"]
        assert meta["referenceId"] == original
        if copy == "two-references":
            assert original == meta["seriesConditions"]["referenceId"]
            assert original != load(path / "comparison.json")["traceId"]
            assert anchor != (path / "comparison.bin").read_bytes()
        else:
            assert "seriesConditions" not in meta
        ref = samples(path, "reference", series["reference"])
        assert len(ref) == 3200
        values = []
        for point in points:
            folder = path / point["folder"]
            trace = load(folder / "experiment.json")
            assert trace["runId"] == point["runId"] and trace["referenceId"] == original
            assert anchor == (folder / "reference.bin").read_bytes()
            run = samples(folder, "trace", series["channel"])
            assert len(run) == 1280 and all(abs(t - u) < 1e-12 for (t, _), (u, _) in zip(run, ref))
            rms = math.sqrt(math.fsum((v - w)**2 for (_, v), (_, w) in zip(run, ref)) / len(run))
            assert rms > 0 and math.isclose(rms, point["value"], rel_tol=1e-12), (path, rms, point["value"])
            values.append(rms)
        results.append({"referenceSHA256": sha256(anchor).hexdigest(), "rmse": values})
    assert results[0] == results[1]
    return results[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory with two-references and legacy")
    print(json.dumps(check(parser.parse_args().directory), indent=2))
