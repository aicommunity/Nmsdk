"""Verify independent predictions against native runs. No archive data enter the training executable."""

import csv
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from check import sha, work
from train_chain import delays, shape
from train_prediction import predict, recognize
from transfer import answers, author

dest = Path("Reports/StructTrainClassic/EremenkoTraining")
# traversal on 51 and 61 (1 = soma first), precision, presentation period, test rows
cases = {
    "modern": (0, 0, False, 1334, 1),
    "early": (1, 0, False, 1334, 1),
    "late": (0, 1, False, 1334, 1),
    "order": (1, 1, False, 1334, 1),
    "round": (1, 1, True, 1334, 1),
    "clock": (1, 1, False, 1333, 1),
    "hist": (1, 1, True, 1333, 1),
    "order150": (1, 1, False, 1334, 150),
    "all150": (1, 1, True, 1333, 150),
    "target": (1, 1, True, 1333, 0),
}
refs = list(author())
other = Path(
    "Docs/ClassicStructTrainExperiments/Эксперименты/Исследование/0 на 1+4 (верное число синапсов)"
)
for e, ref in enumerate(refs, 1):
    assert [
        int(t)
        for t in (other / f"output_data{e}.txt")
        .read_bytes()
        .splitlines()[0]
        .split()[:10]
    ] == ref["D"] + ref["S"]


def join(x):
    return " ".join(map(str, x))


def table(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def archive(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=1) + "\n",
        encoding="utf8",
        newline="\n",
    )


def summ(name):
    folder = work / "out/training" / (name + "-1")
    data = json.loads((folder / "summary.json").read_bytes())
    assert data["exit"] == 0 and data["sha"] == sha(
        work / "tools/training/NeuroModelerConsole.exe"
    )
    for f in ("project.ini", "Model_00.xml", "Parameters_00.xml", "input_data.txt"):
        if (work / "inputs" / name / f).exists():
            assert data["files"][f] == sha(work / "inputs" / name / f)
    return data


def trace(name, calc, order, period, tests, first, rounded, steps):
    with (work / "trace" / (name + ".csv")).open() as f:
        native = list(csv.reader(f))
    assert len(native) == len(calc), (name, len(native), len(calc))
    worst = 0
    for raw, model in zip(native, calc):
        ep, n = int(raw[0]), int(raw[1])
        start, finish = [round(float(t) * 2000) for t in raw[2:4]]
        assert (ep, n) == (model["stage"], model["iteration"])
        assert finish - start + 1 == period
        assert start == (n - 1) * period + max(0, ep - 1) * ((5 + tests) * period + 1)
        assert int(raw[4]) == int(ep == 0 or n == 1)

        def vec(k, typ, raw=raw):
            return [typ(raw[k + 11 * i]) for i in range(5)]

        assert vec(5, float) == [
            float(t) for t in delays(first if not ep else 61, rounded)
        ]
        d, s = vec(6, int), vec(7, int)
        assert d + s == model["graph"], (name, ep, n, d + s, model["graph"])
        assert s == vec(14, int) == vec(15, int), (name, ep, n, "synapses")
        soma = [f"Soma{i}" for i in range(1, 6)]
        segs = [
            f"Dendrite{i}_{j}"
            for i, length in enumerate(d, 1)
            for j in (range(1, length + 1) if order else range(length, 0, -1))
        ]
        physical = raw[-1].split()
        assert physical[: len(segs) + 5] == (soma + segs if order else segs + soma)
        assert not any(
            t.startswith(("Soma", "Dendrite")) for t in physical[len(segs) + 5 :]
        )
        peaks = [round(t * 2000) for t in vec(10, float)]
        assert peaks == model["times"], (name, ep, n, peaks, model["times"])
        delta = [peaks[-1] - t for t in peaks]
        assert delta == [round(y * 2000) for y in vec(11, float)]
        amp = vec(9, float)
        worst = max(worst, max(abs(y - z) for y, z in zip(model["amp"], amp)))
        dd, ds = vec(12, int), vec(13, int)
        # Fifth input is calibration-only. Training never edits that branch.
        assert dd[:4] == model["dd"][:4] and ds[:4] == model["ds"][:4], (name, ep, n)
        steps.append(
            {
                "run": name,
                "stage": ep,
                "iteration": n,
                "start_tick": start,
                "last_tick": finish,
                "change_length": int(raw[4]),
                "D": join(d),
                "S": join(s),
                "dt_ticks": join(delta),
                "D_status": join(dd),
                "S_status": join(ds),
                "tpeak_ticks": join(peaks),
                "peaks": join(amp),
                "target": join(vec(8, float)),
                "analytical_peaks": join(model["amp"]),
                "active": join(vec(15, int)),
            }
        )
    return worst


def errors(v):
    return sum(int(z) != int(50 <= j < 100) for j, z in enumerate(v))


def changes(v, ref):
    assert len(v) == len(ref) == 150
    return [j + 1 for j, (a, b) in enumerate(zip(v, ref)) if a != b]


def verify(name, steps, data):
    seed, order, rounded, period, tests = cases[name]
    first = 61 if not tests else 51
    cold, seq = predict(order, period, rounded, tests, seed, first)
    tag = name + "-cold"
    meta = summ(tag)
    g = shape(work / "out/training" / (tag + "-1"))
    assert g == cold[-1]["graph"]
    peak_err = trace(tag, cold, seed, period, tests, first, rounded, steps)
    row = {
        "run": name,
        "order51": seed if tests else "",
        "order61": order,
        "digits": "4" if rounded else "full",
        "period": period,
        "tests": tests,
        "first": first,
        "cold_iterations": len(cold),
        "initial_D": join(g[:5]),
        "initial_S": join(g[5:]),
        "cold_seconds": len(cold) * period / 2000,
        "iterations": len(seq),
        "training_seconds": len(seq) * period / 2000,
        "matched_stages": "",
        "matched_values": "",
        "model_differences": "",
        "native_differences": "",
        "peak_error": peak_err,
    }
    item = {"cold": meta}
    if not tests:
        assert g == refs[-1]["D"] + refs[-1]["S"]
        return row, item
    run = summ(name)
    assert len(run["stages"]) == 14
    assert shape_of_seed(name) == g
    row["peak_error"] = max(
        peak_err, trace(name, seq, order, period, tests, first, rounded, steps)
    )
    item["sequence"] = run
    predictions = recognize(seq, order, period, rounded)
    equal = equal_values = deltas = 0
    for i, (stage, ref, projection) in enumerate(zip(run["stages"], refs, predictions)):
        index = i + 1
        graph = stage["graph"]
        assert graph == seq[5 * index - 1]["graph"]
        assert len(stage["bits"]) == tests
        archive_g = ref["D"] + ref["S"]
        same = graph == archive_g
        equal += int(same)
        equal_values += sum(a == b for a, b in zip(graph, archive_g))
        flips = changes(projection, ref["bits"])
        deltas += len(flips)
        if name == "modern":
            assert projection == answers[i]["answers"]
        if tests == 150:
            assert projection == stage["bits"], (
                name,
                index,
                "full",
                changes(projection, stage["bits"]),
            )
        data.append(
            {
                "run": name,
                "stage": index,
                "archive_D": join(ref["D"]),
                "D": join(graph[:5]),
                "archive_S": join(ref["S"]),
                "S": join(graph[5:]),
                "match": int(same),
                "delta_D": join([x - y for x, y in zip(graph[:5], ref["D"])]),
                "delta_S": join([x - y for x, y in zip(graph[5:], ref["S"])]),
                "archive_errors": errors(ref["bits"]),
                "analytical_errors": errors(projection),
                "native_errors": errors(stage["bits"]) if tests == 150 else "",
                "different_objects": join(flips),
                "native_51": stage["bits"][50] if tests == 150 else "",
                "native_61": stage["bits"][60] if tests == 150 else "",
            }
        )
    row.update(
        matched_stages=equal,
        matched_values=equal_values,
        model_differences=deltas,
        native_differences=deltas if tests == 150 else "",
    )
    if seed == order == 1:
        assert equal == 14
    return row, item


def shape_of_seed(name):
    for filename in ["Model_00.xml", "Parameters_00.xml"]:
        root = ET.parse(work / "inputs" / name / filename).find(
            "Model/Components/Subject"
        )
        p = root.find("Parameters")
        shape = [
            int(v)
            for f in ("DendriteLength", "NumSynapse")
            for v in p.findtext(f).split()
        ]
        assert p.findtext("ExperimentNum") == "2"
        assert p.findtext("UseAutoPreset", "0") == "0"
        saved = ET.parse(work / "out/training" / (name + "-cold-1") / filename).find(
            "Model/Components/Subject"
        )
        assert ET.tostring(root.find("Components")) == ET.tostring(
            saved.find("Components")
        )
        assert shape == [
            int(v)
            for f in ("DendriteLength", "NumSynapse")
            for v in saved.find("Parameters").findtext(f).split()
        ]
    return shape


if __name__ == "__main__":
    names = sys.argv[1:] or list(cases)
    where = work / "draft" if sys.argv[1:] else dest
    where.mkdir(exist_ok=True, parents=True)
    steps, summary, rows, logs = [], [], [], {}
    for name in names:
        stats, logs[name] = verify(name, steps, rows)
        summary.append(stats)
        print(
            name,
            stats["cold_iterations"],
            stats["iterations"],
            stats["matched_stages"],
            stats["matched_values"],
            stats["model_differences"],
            stats["peak_error"],
            flush=True,
        )
    table(where / "summary.csv", summary)
    table(where / "iterations.csv", steps)
    if rows:
        table(where / "structures.csv", rows)
    archive(where / "runs.json", logs)
