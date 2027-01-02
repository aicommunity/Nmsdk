"""Check the series displayed in the Designer, before and after a save/open cycle."""
import json
import math
from pathlib import Path
import struct
import zlib

CONFIGS = Path(__file__).resolve().parents[2] / "Bin/Configs"
PROJECTS = {
    "watch-cable": CONFIGS / "SpikeSamples/NM-Neurons/CableModel/CableModelTest",
    "watch-pca": CONFIGS / "StructuralTraining/PCAReplay",
}
CABLE = [
    [(base + path, prop, 0) for base in ("CableNeuron3", "CableNeuron")]
    for path, prop in ((".LTZone", "OutputPotential"), (".Soma1.ExcChannel", "Output"))
]
PCA = [
    [("NPCAClassifier.PCA", "PCAResult", col) for col in (0, 1)],
    [("NPCAClassifier.SpikeClassifier.NeuronTrainer1.Neuron.LTZone", "Output", 0)],
]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def cable_archive():
    base = CONFIGS / "NeuronLab/References/CableModelTest"
    meta = json.loads(base.with_suffix(".json").read_bytes())
    columns = meta["columns"]
    size = 1600 * len(columns) * 8
    data = base.with_suffix(".dat").read_bytes()
    require(meta["hz"] == 8000 and meta["rows"] == 1600 and len(set(columns)) == len(columns)
            and columns[:2] == ["t0", "t1"] and int.from_bytes(data[:4], "big") == size, "archive header")
    stream = zlib.decompressobj()
    raw = stream.decompress(data[4:], size + 1)
    require(len(raw) == size and stream.eof and not stream.unused_data and not stream.unconsumed_tail,
            "archive length")
    rows = list(struct.iter_unpack(f"<{len(columns)}d", raw))
    for k, row in enumerate(rows):
        require(abs(row[0]-k/8000) < 1e-12 and abs(row[1]-(k+1)/8000) < 1e-12, "archive time")
        require(row[columns.index("PGenerator.Output")] == int(40 <= k < 48 or 840 <= k < 848),
                "input pulse")
    return dict(zip(columns, zip(*rows)))


def trace(graph, series, address, hz, count, start):
    node, prop, col = address
    require((series["source"], series["property"], series["row"], series["column"]) ==
            (node, prop, 0, col), f"binding {address}")
    values = []
    previous = None
    for t, value in series["samples"]:
        require(math.isfinite(t) and math.isfinite(value) and
                graph["xMin"]-1e-12 <= t <= graph["xMax"]+1e-12 and
                graph["yMin"] <= value <= graph["yMax"], f"clipped or nonfinite {node}")
        # A component update and the end of the engine step may both notify
        # Watch. Keep distinct times even if the value has stopped changing.
        if (t, value) == previous:
            continue
        tick = start + len(values)
        require(abs(t-tick/hz) < 1e-12, f"{node} expected tick {tick}, received t={t}")
        values.append(value)
        previous = (t, value)
    require(len(values) == count-start, f"{node} samples {len(values)}")
    return values


def compare(case, report):
    cable = case == "watch-cable"
    addresses = CABLE if cable else PCA
    hz, batch = (8000, 800) if cable else (2000, 1500)
    if cable:
        archive = cable_archive()
    else:
        fronts = json.loads((PROJECTS[case] / "autoPreset.json").read_bytes())["rising_steps"]
        require(fronts[:2] == [688, 2020], "PCA reference")
    require(report["test"] == case and len(report["evidence"]) == 4, "missing openings")
    initial, summary = {}, []
    for index, row in enumerate(report["evidence"]):
        opening, phase = divmod(index, 2)
        count = (phase+1)*batch
        require(row["opening"] == opening and abs(row["time"]-count/hz) < 1e-12 and
                len(row["graphs"]) == len(addresses), "opening, time or panels")
        record = {"opening": opening, "ticks": count, "samples": []}
        for panel, expected in zip(row["graphs"], addresses):
            require(len(panel["series"]) == len(expected), "series count")
            for series, address in zip(panel["series"], expected):
                name, prop, col = address
                raw = trace(panel, series, address, hz, count, int(prop == "PCAResult"))
                record["samples"].append(len(raw))
                if cable:
                    ref = archive[name + "." + prop]
                    require(all(math.isclose(v, w, rel_tol=1e-10, abs_tol=1e-12)
                                for v, w in zip(raw, ref)), f"cable response {name}")
                elif prop == "PCAResult":
                    # The projection may change sign across implementations.
                    require(max(raw[:80]) - min(raw[:80]) > 1 and len(set(raw[80:])) == 1,
                            f"unexpected projection {col}")
                    if col == 1:
                        require(raw[:80] != first[:80], "two identical projections")
                    else:
                        first = raw
                else:
                    rises = [i for i, v in enumerate(raw) if v > 1e-5 and (not i or raw[i-1] <= 1e-5)]
                    require(rises == [tick for tick in fronts if tick < count], "PCA output fronts")
                    record["rising"] = rises
                if opening == 0:
                    initial[phase, address] = raw
                else:
                    require(initial[phase, address] == raw, f"changed values after reopen: {name}")
        summary.append(record)
    return {"test": case, "measurements": summary}
