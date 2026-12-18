"""Verify the shipped iteration tables and compute the five threshold-crossing differences without running Qt."""

import argparse
import csv
import json
from pathlib import Path

from train_evidence import cases, changes, dest, errors, join, refs, table
from train_prediction import predict, recognize
from transfer import delays, fronts, response


def margins():
    rows = []
    for name in ["order", "round", "clock", "hist"]:
        seed, order, rounded, period, _ = cases[name]
        _, seq = predict(order, period, rounded, 150, seed)
        x = delays.round(4) if rounded else delays
        for e, (last, ref) in enumerate(zip(seq[4::5], refs, strict=True)):
            graph = last["graph"]
            assert graph == ref["D"] + ref["S"]
            start = (e * 155 + 5) * period + e + 1
            tt = fronts(start, x, period)
            v = response(graph[:5], graph[5:], start, x, order, period).max(axis=1)
            for i, (maximum, reference) in enumerate(zip(v, ref["bits"], strict=True)):
                rows.append(
                    {
                        "scenario": name,
                        "stage": e + 1,
                        "iris": i + 1,
                        "front_ticks": join(tt[i]),
                        "peak_no_reset": maximum,
                        "margin": maximum - 0.0115,
                        "predicted": int(maximum > 0.0115),
                        "archive": int(reference),
                    }
                )
    marked = {(r["stage"], r["iris"]) for r in rows if r["predicted"] != r["archive"]}
    return [r for r in rows if (r["stage"], r["iris"]) in marked]


def verify(folder):
    with (folder / "iterations.csv").open(encoding="utf-8-sig") as file:
        iterations = list(csv.DictReader(file))
    with (folder / "summary.csv").open(encoding="utf-8-sig") as file:
        summary = {r["run"]: r for r in csv.DictReader(file)}
    with (folder / "structures.csv").open(encoding="utf-8-sig") as file:
        graphs = list(csv.DictReader(file))
    logs = json.loads((folder / "runs.json").read_bytes())
    totals = 0
    assert summary.keys() == logs.keys()
    for name, spec in logs.items():
        seed, order, rounded, period, tests = cases[name]
        cold, series = predict(order, period, rounded, tests, seed, 51 if tests else 61)
        for tag, calculated in [(name + "-cold", cold), (name, series)]:
            selected = [r for r in iterations if r["run"] == tag]
            for observed, row in zip(selected, calculated, strict=True):
                assert observed["D"] + " " + observed["S"] == join(row["graph"])
                assert observed["S"] == observed["active"]
                assert observed["tpeak_ticks"] == join(row["times"])
                assert observed["stage"] == str(row["stage"]) and observed[
                    "iteration"
                ] == str(row["iteration"])
                assert observed["D_status"].split()[:4] == list(map(str, row["dd"][:4]))
                assert observed["S_status"].split()[:4] == list(map(str, row["ds"][:4]))
                totals += 1
        if not tests:
            assert cold[-1]["graph"] == refs[-1]["D"] + refs[-1]["S"]
            continue
        saved = [r for r in graphs if r["run"] == name]
        projections = recognize(series, order, period, rounded)
        matched = flips = 0
        for e, (step, log, ref, saved_row, output) in enumerate(
            zip(
                series[4::5],
                spec["sequence"]["stages"],
                refs,
                saved,
                projections,
                strict=True,
            )
        ):
            graph = step["graph"]
            assert log["graph"] == graph and saved_row["D"] + " " + saved_row[
                "S"
            ] == join(graph)
            assert saved_row["archive_D"] + " " + saved_row["archive_S"] == join(
                ref["D"] + ref["S"]
            )
            same = graph == ref["D"] + ref["S"]
            assert saved_row["stage"] == str(e + 1)
            assert saved_row["match"] == str(int(same))
            assert saved_row["archive_errors"] == str(errors(ref["bits"]))
            assert saved_row["analytical_errors"] == str(errors(output))
            matched += int(same)
            diff = changes(output, ref["bits"])
            assert join(diff) == saved_row["different_objects"]
            flips += len(diff)
            if tests == 150:
                assert log["bits"] == output, (name, e + 1)
                assert saved_row["native_errors"] == str(errors(log["bits"]))
                for i in [51, 61]:
                    assert saved_row[f"native_{i}"] == log["bits"][i - 1]
        assert matched == int(summary[name]["matched_stages"])
        assert flips == int(summary[name]["model_differences"])
        print(
            f"{name}: {matched}/14; changed decisions (model) {flips}; native tests per stage {tests}"
        )
    assert totals == len(iterations)
    # A shorter recognition phase, input precision and window length must
    # preserve the measured sizes at every iteration for the historical order.
    chain = []
    for name in ("order", "round", "clock", "hist", "order150", "all150"):
        if name not in logs:
            continue
        path = [
            (r["stage"], r["iteration"], r["D"], r["S"])
            for r in iterations
            if r["run"] in (name + "-cold", name)
        ]
        assert len(path) == 22 + 70
        assert not chain or path == chain, name
        chain = path
        assert int(summary[name]["matched_values"]) == 140
    if "all150" in logs:
        assert all(
            m["bits"] == a["bits"]
            for m, a in zip(logs["all150"]["sequence"]["stages"], refs, strict=True)
        )
    if "order150" in logs:
        assert int(summary["order150"]["native_differences"]) == 5
    print(
        f"{totals} native training iterations, {totals * 5} recorded peak times verified."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path, default=dest)
    parser.add_argument(
        "--margins", action="store_true", help="Write the calculated threshold margins."
    )
    args = parser.parse_args()
    verify(args.folder)
    if args.margins:
        table(args.folder / "margins.csv", margins())
