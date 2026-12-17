"""Assemble evidence from the original archives and clean solver runs; no reference updates."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
import transfer as t
from check import base, sha, work
from cold import cases, cold, previous
from install import root
from inverse import mean, structure

out = Path("Reports/StructTrainClassic/EremenkoReproduction")
out.mkdir(exist_ok=True, parents=True)


def load(p):
    return json.loads(p.read_bytes())


def save(name, v):
    (out / name).write_text(
        json.dumps(v, ensure_ascii=False, indent=1) + "\n",
        encoding="utf8",
        newline="\n",
    )


def table(name, rows):
    with (out / name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def measured(label, case="iris-mean"):
    f = work / "out" / label / (case + "-1")
    r = load(f / "summary.json")
    assert (
        r["exit"] == 0 and len(r["stages"]) == 1 and len(r["stages"][0]["bits"]) == 150
    )
    r["output_sha256"] = sha(f / "output_data1.txt")
    return r


def signal(label, name, series="measure"):
    return np.loadtxt(
        work
        / "out"
        / label
        / (series + "-1")
        / "StatisticLog"
        / ("Subject." + name + ".txt")
    )


def check_init():
    data = []
    for label, pulse, rdk, n in [
        ("old", 0, 0, 4),
        ("I", 0, 0, 4),
        ("init_uninit", 0, 0, 4),
        ("keepInit", 1, 0, 22),
        ("init", 0, 1, 22),
        ("II", 1, 1, 22),
        ("head", 1, 1, 22),
        *([("merge91core", 1, 1, 22)] if "--boundary" in sys.argv else []),
    ]:
        row = {"label": label, "pulse": pulse, "rdk": rdk, "conducting": n}
        for i in range(1, 23):
            peak = max(
                signal(label, f"Neuron.Dendrite1_12.ExcSynapse{i}.Output", "fan-clean")[
                    :, 2
                ]
            )
            assert (peak > 0) == (i <= n), (label, i)
            row[f"s{i}_nS"] = peak * 1e9
        row["binary"] = load(work / "out" / label / "fan-clean-1/summary.json")["sha"]
        data.append(row)
    table("synapses.csv", data)
    rows = []
    for key, n in [("init_uninit_trace-modern", 4), ("trace-modern", 22)]:
        d = work / "waves" / key
        graph = list(csv.DictReader((d / "structure.csv").open()))
        assert sum(r["k"] != "0" for r in graph) == 94
        for r in graph:
            assert r["ready"] == r["active"] == "1"
            if r["k"] != "0":
                assert r["connected"] == "1"
            assert int(r["init"]) == int(r["i"] != "1" or int(r["k"]) <= n)
            rows.append(dict(binary=key, **r))
    table("initialization.csv", rows)


def waves():
    rows = {}
    for key, n in [("old", 4), ("head", 22)]:
        for i, name in enumerate(
            [
                "Source1.Output",
                "Neuron.Dendrite1_12.ExcChannel.Output",
                "Neuron.LTZone.OutputPotential",
                "Neuron.LTZone.Output",
            ]
        ):
            a = signal(key, name)
            if not rows:
                rows.update(tick=a[:, 0].astype(int), ms=a[:, 1] * 1000)
            assert np.array_equal(a[:, 0], rows["tick"])
            rows[key + "_" + ["stim", "channel", "ltz", "spike"][i]] = a[:, 2]
        rows[key + "_nS"] = 1e9 * (
            signal(key, "Neuron.Dendrite1_12.ExcSynapse1.Output")[:, 2]
            + (n - 1) * signal(key, "Neuron.Dendrite1_12.ExcSynapse2.Output")[:, 2]
        )
        for i, length in enumerate([12, 17, 11, 12, 1], 1):
            rows[f"{key}_soma{i}"] = signal(key, f"Neuron.Soma{i}.ExcChannel.Output")[
                :, 2
            ]
    assert np.array_equal(rows["old_stim"], rows["head_stim"])
    assert np.flatnonzero(rows["old_channel"] != rows["head_channel"])[0] == 500
    assert np.flatnonzero(rows["head_spike"])[0] == 658 and max(rows["old_spike"]) == 0
    table("signal51.csv", [dict(zip(rows, row)) for row in zip(*rows.values())])


def stage_data():
    raw = list(t.author())
    rows = t.compare()
    tests = t.reconstruction()
    assert not any(x["mismatch"] for x in rows if x["version"] != "paper")
    assert len(rows) == 44 and not any(
        x["flips"] for x in tests if x["test"] == "historical"
    )
    result = []
    for i, rec in enumerate(raw):
        j = i + 1
        cur, old, orig = rows[i * 3 : i * 3 + 3]
        tests_i = {r["test"]: r for r in tests if r["stage"] == j}
        calc = tests_i["historical"]
        folder = root / f"Lag{j:02}"
        x = np.loadtxt(folder / "input_data.txt")
        assert (
            t.bits(t.response(rec["D"], rec["S"], 0, x).max(axis=1) > 0.0115)
            == rec["bits"]
        )
        assert np.all(
            t.fronts(0, x)
            == t.fronts((i * 155 + 5) * 1333 + i + 1, t.delays.round(4), 1333)
            + np.array(rec["D"])
        )
        result.append(
            {
                "stage": j,
                "paper": orig["errors"],
                "old": old["errors"],
                "current": cur["errors"],
                "frozen": orig["estimated_errors"],
                "reconstructed": calc["errors"],
                "decisions_changed": sum(
                    a != b for a, b in zip(rec["bits"], cur["observed"])
                ),
                "changes_fixed": tests_i["same_clock"]["flips"],
                "changes_lag": tests_i["lag"]["flips"],
                "changes_rounded_lag": tests_i["lag4"]["flips"],
                "changes_final": calc["flips"],
                "author51": int(rec["bits"][50]),
                "author61": int(rec["bits"][60]),
                "author_D": " ".join(map(str, rec["D"])),
                "author_S": " ".join(map(str, rec["S"])),
                "current_D": " ".join(map(str, cur["D"])),
                "current_S": " ".join(map(str, cur["S"])),
            }
        )
    for k, i in [(50, 0), (60, 13)]:
        assert structure(t.delays[k]) == (raw[i]["D"], raw[i]["S"])
    save("analysis.json", {"verification": rows, "diagnostics": tests})
    table("stages.csv", result)
    print(
        "stage totals",
        {key: sum(r[key] for r in result) for key in list(result[0])[6:11]},
    )
    for key in dict.fromkeys(r["test"] for r in tests):
        print(key, sum(r["flips"] for r in tests if r["test"] == key))
    return result


def recognition(partial):
    source = t.answers[-1]
    arch = source["archive"]
    current = source["answers"]
    expected = mean()
    assert expected["fp"] == 19 and expected["fn"] == 1
    assert expected["bits"] == t.bits(
        t.response(
            expected["D"],
            expected["S"],
            0,
            np.loadtxt(root / "Mean2022/input_data.txt"),
        ).max(axis=1)
        > 0.0115
    )
    native = []

    def include(label, case, answer, shape):
        row = measured(label, case)
        st = row["stages"][0]
        assert st["bits"] == answer and st["graph"] == shape, (label, case, st)
        native.append(row)

    graph = [12, 17, 11, 12, 1, 22, 28, 21, 22, 1]
    for label in ("old", "I", "II", "III", "head"):
        include(label, "iris-mean", arch if label in ("old", "I") else current, graph)
        for f in ("Model_00.xml", "Parameters_00.xml", "input_data.txt"):
            assert sha(base / "iris-mean" / f) == native[-1]["files"][f]
    include("head", "inactive-full", arch, graph)
    for f in ("Model_00.xml", "Parameters_00.xml", "input_data.txt"):
        assert sha(root / "Mean4" / f) == native[-1]["files"][f]
    log = [
        json.loads(line)
        for line in (work / "interactive/replay-mean/native.jsonl")
        .read_bytes()
        .splitlines()
    ]
    assert log[-1] == {"event": "passed", "answers": 150, "iterations": 0}
    assert "".join(str(r["answer"]) for r in log if r["event"] == "answer") == arch
    if not partial:
        for version in ("old", "head"):
            include(version, "from-head", arch if version == "old" else current, graph)
        include(
            "head", "final-Mean2022", expected["bits"], expected["D"] + expected["S"]
        )
        for i, rec in enumerate(t.author(), 1):
            if (
                i in (2, 6)
                or "--all-stages" in sys.argv
                or (work / f"out/head/final-Lag{i:02}-1/summary.json").exists()
            ):
                include("head", f"final-Lag{i:02}", rec["bits"], rec["D"] + rec["S"])
    if "--all-stages" in sys.argv:
        assert not partial
        for row in native:
            if row["case"].startswith("final-"):
                path = root / row["case"].removeprefix("final-")
                for name in ["Model_00.xml", "Parameters_00.xml", "input_data.txt"]:
                    assert sha(path / name) == row["files"][name], (path, name)
    if (work / "out/filefix/trailing-mean-1/summary.json").is_file():
        include(
            "filefix", "trailing-mean", expected["bits"], expected["D"] + expected["S"]
        )
    if "--release" in sys.argv:
        installed = sha(Path("Bin/Platform/Win/NeuroModelerConsole.exe"))
        for case, folder, pattern in [
            ("Mean4", root / "Mean4", arch),
            ("iris-mean", base / "iris-mean", current),
        ]:
            include("release", case, pattern, graph)
            assert native[-1]["sha"] == installed
            for f in ("Model_00.xml", "Parameters_00.xml", "input_data.txt"):
                assert sha(folder / f) == native[-1]["files"][f]
    if "--boundary" in sys.argv:
        include("merge91core", "iris-mean", current, graph)
        for f in ("Model_00.xml", "Parameters_00.xml", "input_data.txt", "project.ini"):
            assert native[0]["files"][f] == native[-1]["files"][f]
    save("runs.json", {"runs": native, "interactive": log, "mean2022": expected})
    # Ablate the two factors without retuning the threshold or using the class labels to construct the graph.
    ablation = []
    for D, S in [(graph[:5], graph[5:]), (expected["D"], expected["S"])]:
        for lag in (0, 1):
            for digits in [None, 4]:
                for window in (1334, 1333):
                    x = t.delays if digits is None else t.delays.round(digits)
                    y = t.response(D, S, 0, x, lag, window).max(axis=1) > 0.0115
                    ablation.append(
                        {
                            "D2": D[1],
                            "S2": S[1],
                            "lag": lag,
                            "decimals": digits,
                            "window": window,
                            "fp": int(sum(y & ~t.truth)),
                            "fn": int(sum(~y & t.truth)),
                            "bits": t.bits(y),
                        }
                    )
    table("mean_factors.csv", ablation)
    peaks = {}
    for n in (4, 22):
        v = t.response(graph[:5], [n] + graph[6:])
        peaks[n] = v.max(axis=1)
    profiles = []
    for n in range(1, 23):
        peak = t.response(graph[:5], [n] + graph[6:]).max(axis=1)
        decision = peak > 0.0115
        profiles.append(
            {
                "S1": n,
                "fp": int(sum(decision & ~t.truth)),
                "fn": int(sum((~decision) & t.truth)),
                "errors": int(sum(decision != t.truth)),
                "peak51": peak[50],
                "peak61": peak[60],
            }
        )
    table("sensitivity.csv", profiles)
    rows = [
        dict(
            id=j + 1,
            truth=int(truth),
            archive=int(x),
            current=int(y),
            compat=int(native[5]["stages"][0]["bits"][j]),
            reconstruction=int(expected["bits"][j]),
            changed=int(x != y),
            peak4=peaks[4][j],
            peak22=peaks[22][j],
            **{f"t{k + 1}": z for k, z in enumerate(t.delays[j])},
        )
        for j, (truth, x, y) in enumerate(zip(t.truth, arch, current))
    ]
    table("objects.csv", rows)
    print(
        "flips",
        sum(x["changed"] for x in rows),
        "51",
        rows[50]["peak4"],
        rows[50]["peak22"],
    )


def cold_tests():
    previous_runs = previous()
    old = {
        key: load(
            Path("Reports/StructTrainAutoPreset/Validation") / key / "results.json"
        )
        for key in ("I", "II", "III")
    }
    rows = []
    for key in cases:
        dims = cold("head", key)
        row = {
            "key": key,
            "D": " ".join(map(str, dims[:5])),
            "S": " ".join(map(str, dims[5:])),
        }
        for i in [1, 2, 3]:
            prev = previous_runs[f"learner-{key}-r{i}"]
            assert prev["dendrites"] + prev["synapses"] == dims, key
        for version, runs in old.items():
            subset = [r for r in runs if r["mode"] == "A" and str(r["key"]) == str(key)]
            assert len(subset) == 3
            row[version] = sum(
                (s["final"]["D"] + s["final"]["S"]) == dims for s in subset
            )
            assert row[version] == 3
            row[version + "_iterations"] = subset[0]["iterations"]
        rows.append(row)
    table("cold.csv", rows)


if __name__ == "__main__":
    check_init()
    waves()
    stage_data()
    partial = "--partial" in sys.argv
    recognition(partial)
    if not partial:
        cold_tests()
        import file_protocol

        epoch = load(work / "epoch1.json")
        assert {r["label"] for r in epoch} == {
            "old",
            "head",
            "init_uninit",
            "keepInit",
            "init",
        }
        for row in epoch:
            before = row["label"] in ("old", "init_uninit")
            assert row["active"] == list(range(1, 5 if before else 14))
            assert row["structure"] == [
                6,
                12,
                9,
                11,
                1,
                14 if before else 13,
                22,
                18,
                21,
                1,
            ]
        save("epoch1.json", epoch)
        file_protocol.test("head")
        file_protocol.test("filefix")
        keys = ["head", "filefix"]
        if (work / "release-protocol.json").is_file():
            release = load(work / "release-protocol.json")
            for r, f in zip(release, load(work / "filefix-protocol.json"), strict=True):
                assert (
                    r["kind"] == f["kind"]
                    and r["mode"] == f["mode"]
                    and r["stages"] == f["stages"]
                )
            keys.append("release")
        save(
            "file_protocol.json",
            {key: load(work / f"{key}-protocol.json") for key in keys},
        )
