"""Validate all physical graphs and training traces. Run after cold_panel and cold_phase."""

import csv
import json
import math
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import numpy as np
from check import sha, work
from cold_alignment import audit
from cold_archive import book, clocks, draft, extra, recorded, series, source_sha, study
from cold_panel import base, out, panel, pattern, profiles, xmls
from cold_phase import clockname
from train_prediction import learn, peak


def load(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def vals(vec):
    return " ".join(map(str, vec))


def table(name, data):
    with (out / name).open("w", encoding="utf-8-sig", newline="") as target:
        w = csv.DictWriter(target, list(data[0]), lineterminator="\n")
        w.writeheader()
        for r in data:
            w.writerow({k: vals(v) if isinstance(v, list) else v for k, v in r.items()})


def time_to_ticks(t):
    x = 2000 * float(t)
    assert abs(x - round(x)) < 1e-7
    return round(x)


def validate_xml(path, measurement):
    for file in xmls:
        subject = ET.parse(path / file).find("Model/Components/Subject")
        par = subject.find("Parameters")
        assert subject.get("Class") == "NNeuronLearner"
        assert int(par.findtext("HistoricalCompatibility")) == measurement["mode"]
        assert (
            par.findtext("IsNeedToTrain") == "0"
            and par.findtext("UseAutoPreset", "0") == "0"
        )
        assert list(map(float, par.findtext("InputPattern").split())) == pattern(
            measurement["key"]
        )
        for attr, k in [("DendriteLength", "D"), ("NumSynapse", "S")]:
            assert list(map(int, par.findtext(attr).split())) == measurement[k]
        if file == xmls[0]:
            neuron = subject.find("Components/Neuron/Components")
            for i, (d, s) in enumerate(zip(measurement["D"], measurement["S"]), 1):
                prefix = f"Dendrite{i}_"
                assert {e.tag for e in neuron if e.tag.startswith(prefix)} == {
                    prefix + str(k) for k in range(1, d + 1)
                }
                terminal = neuron.find(prefix + str(d) + "/Components")
                sy = {
                    e.tag: float(e.findtext("Parameters/Resistance"))
                    for e in terminal
                    if e.tag.startswith("ExcSynapse")
                }
                assert sy == {
                    f"ExcSynapse{n}": 86e6 if n == 1 else 1e9 for n in range(1, s + 1)
                }


def first_ticks(delays, origin):
    # Compare as seconds AFTER converting both timestamps, just as in PulseLib.
    initial = [int(t * 2000) for t in delays]
    return [
        h + int(((origin + h) / 2000.0 - origin / 2000.0) < u)
        for h, u in zip(initial, delays)
    ]


@lru_cache(None)
def sensitivity(d, s):
    """Amplitude response to a unit deficit from the terminal resting voltage.
    The input of the terminal negative channel is -1. During the pulse
    the deviation propagates with factor 1-0.05*(1+g)^2 rather than 0.95.
    All other segments have the same passive filter.
    """
    diff = [0.0] * (d + 1)
    p = 0.0
    rest = 1.0
    for j in range(peak(d, s)[0] + 1):
        p += (1 - p) / 2 if j < 2 else -p / 10
        g = 0.01 * (1000 / 86 + s - 1) * p
        diff[0] = (1 - 0.05 * (1 + g) ** 2) * diff[0] + 0.05 * (2 * g + g * g) * rest
        rest *= 0.95
        for i in range(1, d + 1):
            diff[i] += 0.05 * (diff[i - 1] - diff[i])
    return diff[-1]


def verify(path, key, mode, origin=0, delay=0.1):
    m = load(path / "measurement.json")
    assert (key, mode) == (m["key"], m["mode"])
    assert m["finished"] and int(m["stored_mode"]) == mode
    assert (
        sha(work / "tools" / path.parent.name / "NeuroModelerConsole.exe") == m["sha"]
    )
    assert m["source"] == {
        file.name: sha(file)
        for file in (work / "inputs" / path.name).iterdir()
        if file.is_file()
    }
    validate_xml(path, m)
    if path.parent.name == "head":
        return m
    stop = list(map(float, (path / "stop.csv").read_text().split(",")))
    assert stop[2:5] == [mode, 2000, 1.5]
    x = pattern(key)
    effective = [math.floor(y * 10000 + 0.5) / 10000 if mode == 2 else y for y in x]
    delays = [delay + y for y in effective]
    assert delays == stop[5:], (delays, stop[5:])
    first = first_ticks(delays, origin)
    # Pass first-front times to the independent passive predictor, away
    # from grid boundaries, so no additional rounding is involved.
    calc = learn(
        None,
        (np.array(first) - 0.25) / 2000 - 0.1,
        int(mode != 0),
        1333 if mode == 2 else 1334,
    )
    period = 1333 if mode == 2 else 1334
    with (path / "history.csv").open() as f:
        native = list(csv.reader(f))
    assert len(native) == int(stop[1]) == len(calc), (
        path,
        len(native),
        stop[1],
        len(calc),
    )
    assert time_to_ticks(stop[0]) == len(native) * period
    steps = []
    if path.parent.name == "phase":
        stamps = [[] for _ in range(5)]
        with (path / "fronts.csv").open() as f:
            for t, src, reset, now, u in csv.reader(f):
                if int(t) >= len(native) * period * 500:
                    continue
                i = int(src.removeprefix("Source")) - 1
                assert float(reset) == origin / 2000 and float(u) == delays[i]
                assert time_to_ticks(now) == int(t) // 500 + origin
                stamps[i].append(int(t) // 500)
        assert stamps == [[t + 1333 * i for i in range(len(native))] for t in first]
    for j, (r, q) in enumerate(zip(native, calc)):

        def v(idx, func=int, r=r):
            return [func(r[idx + i * 11]) for i in range(5)]

        assert (int(r[0]), int(r[1]), int(r[4])) == (0, j + 1, 1)
        assert (time_to_ticks(r[2]), time_to_ticks(r[3])) == (
            j * period,
            (j + 1) * period - 1,
        )
        assert v(5, float) == x
        d, s = v(6), v(7)
        assert d + s == q["graph"], (path, j + 1, d, s, q["graph"])
        assert s == v(14) == v(15)
        if j == 0:
            assert d + s == [1] * 10
        soma = [f"Soma{i}" for i in range(1, 6)]
        seg = [
            f"Dendrite{i}_{k}"
            for i, n in enumerate(d, 1)
            for k in (range(1, n + 1) if mode else range(n, 0, -1))
        ]
        assert r[-1].split() == (soma + seg if mode else seg + soma) + [
            "LTZone",
            "PosGenerator",
            "NegGenerator",
        ]
        assert v(12) == q["dd"] and v(13) == q["ds"], (path, j, "direction")
        times = v(10, time_to_ticks)
        assert times == q["times"], (path, j, times, q["times"])
        dt = v(11, time_to_ticks)
        assert dt == [times[-1] - t for t in times]
        target, amp = v(8, float), v(9, float)
        gap = [a - b for a, b in zip(target, amp)]
        errors = []
        for i, (n, k) in enumerate(zip(d, s)):
            front = first[i] + (1333 - period) * j
            # One zero-output tick at reset. Subsequent structural
            # adjustments consume the first tick of their window.
            deficit = 0.05 * 0.95 ** (front - 1 - int(j > 0))
            prediction = peak(n, k)[1] - deficit * sensitivity(n, k)
            errors.append(abs(prediction - amp[i]))
        steps.append(
            {
                "run": path.name,
                "N": j + 1,
                "first_tick": j * period,
                "last_tick": (j + 1) * period - 1,
                "D": d,
                "S": s,
                "D_status": v(12),
                "S_status": v(13),
                "peak_ticks": times,
                "dt_ticks": dt,
                "target": target,
                "amp": amp,
                "difference": gap,
                "passive_max_abs_error": max(errors),
            }
        )

    def settled(status):
        return 1 + max((r["N"] for r in steps if any(r[status])), default=0)

    final = steps[-1]
    assert final["D"] == m["D"] and final["S"] == m["S"]
    assert not any(final["D_status"] + final["S_status"])
    worst = max(r["passive_max_abs_error"] for r in steps)
    assert worst < 1e-12, (path, worst)
    result = {
        "key": key,
        "mode": mode,
        "run": path.name,
        "D": m["D"],
        "S": m["S"],
        "N": len(steps),
        "Nd": settled("D_status"),
        "Ns": settled("S_status"),
        "seconds": stop[0],
        "ticks": len(steps) * period,
        "dt_ticks": final["dt_ticks"],
        "max_dt_ms": max(map(abs, final["dt_ticks"])) / 2,
        "max_amplitude_error": max(map(abs, final["difference"])),
        "difference": final["difference"],
        "target": final["target"],
        "amplitude": final["amp"],
        "max_passive_error": worst,
        "pattern": x,
        "stimulus_s": delays,
        "origin_ticks": origin,
        "fronts": first,
    }
    return result, steps


def previous_controls(samples, traces):
    # Earlier console controls are a different source from the two
    # primary tables. Do not fill blank author fields with our measurements.
    previous = out.parent / "EremenkoReproduction/cold.csv"
    old = {r["key"]: r for r in rows(previous)}
    recent = out.parent / "EremenkoTraining/iterations.csv"
    comparison_trace = rows(recent)
    mean = Path(
        "Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/IrisMean2022.json"
    )
    results = []
    for key in panel:
        current = samples[key, 0]
        other = old[key]
        same = all(vals(current[g]) == other[g] for g in ("D", "S"))
        assert same and all(
            current["N"] == int(other[f"{p}_iterations"]) for p in ("I", "II", "III")
        )
        results.append(
            {
                "key": key,
                "mode": 0,
                "source": "EremenkoReproduction/cold.csv",
                "N": current["N"],
                "D": current["D"],
                "S": current["S"],
                "matching_steps": None,
            }
        )
    for key, run in [
        ("51", "all150-cold"),
        ("61", "target-cold"),
        ("mean", "IrisMean2022"),
    ]:
        if key == "mean":
            ref = load(mean)["training"]
        else:
            ref = [
                {a: list(map(int, t[a].split())) for a in ("D", "S")}
                for t in comparison_trace
                if t["run"] == run
            ]
        now = traces[samples[key, 2]["run"]]
        assert len(ref) == len(now)
        matched = sum(all(x[k] == y[k] for k in ("D", "S")) for x, y in zip(now, ref))
        assert matched == len(now)
        results.append(
            {
                "key": key,
                "mode": 2,
                "source": run,
                "N": len(now),
                "D": now[-1]["D"],
                "S": now[-1]["S"],
                "matching_steps": matched,
            }
        )
    stages = recorded()["sequential"]
    for i, k in ((0, "51"), (-1, "61")):
        assert all(stages[i][v] == samples[k, 2][v] for v in ("D", "S"))
    return results, [previous, recent, mean]


def comparison(ref, obs):
    rich = "N" in ref
    fields = ["D", "S", "N", "Nd", "Ns"]
    mismatch = [
        i + 1 for i in range(5) if any(ref[a][i] != obs[a][i] for a in ("D", "S"))
    ]
    row = dict(
        key=ref["key"],
        sheet_row=ref["row"],
        case=ref["case"],
        repeat=ref["repeat"],
        mode=obs["mode"],
        run=obs["run"],
        source_pattern=ref["pattern"],
        source_max_pattern_error_s=max(
            abs(u - v) for u, v in zip(ref["pattern"], obs["pattern"])
        ),
        **{"archive_" + k: ref.get(k) for k in fields},
        **{k: obs[k] for k in fields},
        graph_equal=int(not mismatch),
        different_branches=mismatch,
        counts_equal=int(all(obs[a] == ref[a] for a in fields[2:])) if rich else None,
        source_dt_ticks=None,
        dt_ticks=obs["dt_ticks"],
        delta_ticks=None,
        source_target=None,
        source_difference=None,
        max_target_delta=None,
        max_difference_delta=None,
    )
    if rich:
        orig = [time_to_ticks(v) for v in ref["dt_s"]]

        def delta(name):
            return max(abs(u - v) for u, v in zip(ref[name], obs[name]))

        row.update(
            source_dt_ticks=orig,
            delta_ticks=[v - u for u, v in zip(orig, obs["dt_ticks"])],
            source_target=ref["target"],
            source_difference=ref["difference"],
            max_target_delta=delta("target"),
            max_difference_delta=delta("difference"),
        )
    return row


def main():
    out.mkdir(parents=True, exist_ok=True)
    samples = {}
    traces = {}
    runs = {}
    manifest = {}

    def collect(key, mode, name, clock=None, delay=0.1):
        if name in runs:
            return runs[name]
        tool = "phase" if clock is not None else "panel"
        directory = work / "out" / tool / name
        obs, records = verify(directory, key, mode, clock or 0, delay)
        if clock is None:
            head = verify(work / "out/head" / name, key, mode)
            pair = load(directory / "measurement.json")
            for k in (
                "D",
                "S",
                "source",
                "limit",
                "key",
                "mode",
                "finished",
                "stored_mode",
            ):
                assert head[k] == pair[k]
        traces[name] = records
        runs[name] = obs
        for label in ("head", "panel") if clock is None else ("phase",):
            place = work / "out" / label / name
            manifest[label + "/" + name] = dict(
                **load(place / "measurement.json"),
                logs={
                    f: sha(place / f)
                    for f in (
                        "Model_00.xml",
                        "Parameters_00.xml",
                        "stop.csv",
                        "history.csv",
                        "fronts.csv",
                    )
                    if (place / f).exists()
                },
            )
        return obs

    for key in panel:
        for i, profile in enumerate(profiles):
            samples[key, i] = collect(key, i, key + "-" + profile)
    assert len(samples) == 39
    checks, sources = previous_controls(samples, traces)
    primary = series()
    references = primary + extra()
    comparison_rows = [
        comparison(r, samples[r["key"], mode]) for r in references for mode in range(3)
    ]
    ctrl = collect("129", 2, clockname("129", 0), 0)
    assert all(v == samples["129", 2][k] for k, v in ctrl.items() if k != "run")
    assert [dict(r, run="") for r in traces[ctrl["run"]]] == [
        dict(r, run="") for r in traces["129-historical"]
    ]
    shifted = collect("129", 2, "129-historical-delay", delay=0.10049)
    settled = collect("37", 2, "37-historical-settled", delay=0.35)
    conditional = []
    for ref in primary:
        key = ref["key"]
        k = clocks(ref, True)
        assert k is not None
        # The independent 128 s intervention already covers this case.
        tick = 256000 if key == "129" and k else k
        observed = (
            collect(key, 2, clockname(key, tick), tick) if tick else samples[key, 2]
        )
        row = comparison(ref, observed)
        target = peak(1, 1)[1]
        stationary = [target - peak(d, s)[1] for d, s in zip(ref["D"], ref["S"])]
        row.update(
            offset_ticks=tick,
            fronts=observed["fronts"],
            sample_full_precision_ticks=clocks(ref, False),
            archive_to_stationary=max(
                abs(a - b) for a, b in zip(stationary, ref["difference"])
            ),
            archive_target_to_stationary=max(abs(v - target) for v in ref["target"]),
        )
        conditional.append(row)
    for obs, src in ((shifted, 31), (settled, 24)):
        r = comparison(next(x for x in primary if x["row"] == src), obs)
        assert r["graph_equal"] and r["counts_equal"] and not any(r["delta_ticks"])
    assert len(manifest) == 95, len(manifest)
    table("measurements.csv", list(samples.values()))
    table("archive.csv", comparison_rows)
    alignment = audit()
    table("alignment.csv", alignment)
    table("controls.csv", checks)
    table("phase.csv", conditional)
    table(
        "sensitivity.csv",
        [
            v
            for v in runs.values()
            if v["run"] not in {o["run"] for o in samples.values()}
        ],
    )
    table("iterations.csv", [r for group in traces.values() for r in group])

    def trajectory(key, mode):
        return [(v["D"], v["S"]) for v in traces[samples[key, mode]["run"]]]

    summary = {
        "secondary_table": {
            "file": draft.as_posix(),
            "sha256": source_sha(draft),
            "direct_lengths": sum(
                t["recorded_D"] == t["listed_id_estimate"] for t in alignment
            ),
            "aligned_lengths": sum(
                t["recorded_D"] == t["candidate_estimate"] for t in alignment
            ),
            "conditional_lengths": sum(
                t["candidate_clock_ticks"] is not None for t in alignment
            ),
        },
        "processes": len(manifest),
        "configurations": len(samples),
        "iterations": sum(len(traces[v["run"]]) for v in samples.values()),
        "primary_sources": {p.as_posix(): source_sha(p) for p in [book, study]},
        "sources": {
            p.as_posix(): sha(p)
            for p in sources
            + [
                base.relative_to(Path.cwd()) / "reference.json",
                base.relative_to(Path.cwd()) / "epoch-51-61/input_data.txt",
            ]
        },
        "max_passive_error": max(r["max_passive_error"] for r in samples.values()),
        "alternate_matches": sum(
            int(r["graph_equal"] and r["counts_equal"] and not any(r["delta_ticks"]))
            for r in conditional
        ),
        "identical_full_trajectory": [
            key for key in panel if trajectory(key, 1) == trajectory(key, 2)
        ],
        "modes": {},
    }
    for mode, name in enumerate(profiles):
        group = [samples[k, mode] for k in panel]
        match = [r for r in comparison_rows if r["mode"] == mode]
        main10 = [r for r in match if r["repeat"]]
        summary["modes"][name] = {
            "majority_graph_matches": sum(
                sum(x["graph_equal"] for x in match if x["key"] == k)
                > len([x for x in match if x["key"] == k]) / 2
                for k in panel
            ),
            "matching_repeats": sum(r["graph_equal"] for r in main10),
            "matching_counts": sum(r["counts_equal"] for r in main10),
            "matching_peaks_on_grid": sum(not any(r["delta_ticks"]) for r in main10),
            "matches_all_discrete": sum(
                r["graph_equal"] and r["counts_equal"] and not any(r["delta_ticks"])
                for r in main10
            ),
            "iterations": sum(x["N"] for x in group),
            "model_seconds": sum(x["ticks"] for x in group) / 2000,
            "max_dt_ms": max(x["max_dt_ms"] for x in group),
            "max_amplitude_difference": max(x["max_amplitude_error"] for x in group),
            "outside_tolerance": [
                x["key"]
                for x in group
                if x["max_dt_ms"] > 5 or x["max_amplitude_error"] > 0.000285
            ],
        }
    for name, obj in (("summary", summary), ("manifest", manifest)):
        (out / (name + ".json")).write_bytes(
            (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()
        )
    print(
        json.dumps(
            {
                k: v
                for k, v in summary.items()
                if k not in ("primary_sources", "sources")
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
