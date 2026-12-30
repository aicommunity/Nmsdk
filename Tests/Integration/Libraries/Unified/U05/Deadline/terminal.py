"""Check U05.12 endpoints and waveforms against pulse equations and earlier data."""
import argparse
import json
from pathlib import Path
import numpy as np
from prior_terminal import (IDS, PRIOR, TOL, audit, baseline, compare_archive,
                            observations, require, check_record, projection)
from replay import MODES


def translation(rows, original, extra, threshold_equal, tag):
    require(set(rows)==set(original) or not threshold_equal, tag+" trial labels")
    count, maximum = 0, 0.
    for name, row in rows.items():
        if not threshold_equal and name.startswith("k_"):
            continue
        earlier = original[name]
        require(np.array_equal(earlier[:, :4], row[:, :4]), tag+" drive")
        voltage_error = float(np.max(np.abs(earlier[:-extra, 4]-row[extra:, 4])))
        maximum = max(maximum, voltage_error)
        require(voltage_error<=TOL and np.array_equal(earlier[:-extra, 5], row[extra:, 5])
                and not row[:extra, 5].any() and not earlier[-extra:, 5].any(),
                tag+" translation "+name)
        count += 1
    return count, maximum


def shifted(base, paths, gain, events, corners, threshold):
    """New last-pulse perturbations, excluded from both selection and K2."""
    source = {}
    for j, addr in enumerate((12,73)):
        for k, corner in enumerate(corners, 1):
            trial = events[corner].copy()
            require(trial[j,520:540].all() and not trial[j,540], "terminal pulse width")
            trial[j,520], trial[j,540] = 0,1
            source[f"shift{addr}_{k}"] = trial
    rec = audit.read_traces(base/"shift.tsv", set(source) if threshold < 1. else set(), header=False)
    result = dict(shift12=[], shift73=[], shifted_trials=len(rec), shifted_error=0.)
    for label, x in source.items():
        if label not in rec:
            continue
        fronts, _, _, err = check_record(label, rec[label], x, *projection(paths,gain,x), threshold)
        result["shifted_error"] = max(result["shifted_error"], err)
        result[label.split("_")[0]].append(fronts[0] if fronts else 1600)
    return result


def verify(root, key, plans):
    folder = root/key
    i = int(key[-2:])
    new = "W"+key[1:]
    old = ("W16" if key[1:3] == "12" else "W12")+key[-2:]
    gain, previous = audit.GAINS[new[:-2]], audit.GAINS[old[:-2]]
    events, tests = audit.stimuli(i)
    own = f"refP{i}"
    corners = [f"corner{i}_{d}" for d in ("mm", "mp", "pm", "pp")]
    names = [own, f"refN{i}", f"shiftP{i}", *corners, "edge1"]
    calibration = [own, "quiet", "lineA", "lineB", *(f"drop{k}" for k in range(1, 7)), *corners]
    direct = audit.check_paths(PRIOR/f"D{i:02d}", i)
    h0, original, old_bounds = baseline(old, i, direct, events[own])
    h1, target, new_bounds = baseline(new, i, direct, events[own])
    fixed = old_bounds[3]
    before, _, _ = observations(folder/"before.tsv", original, gain, events, names, (fixed,))
    result = dict(old=old, new=new, old_shift=h0, new_shift=h1, aliases={}, before=before,
                  translated_records=0, translation_error=0., unchanged_k2=0)
    owners = {}
    for branch in MODES:
        decision = plans[branch]
        extra = decision["offset"] - h1
        require(decision["aligned"] and h1 == decision["optimal_offset"]
                and 0 <= extra <= int(branch[1:]), key+" permitted shift")
        owner = owners.setdefault(extra, branch)
        result["aliases"][branch] = owner
        base = folder/branch
        require(base.is_dir() == (branch == owner), key+" distinct designs")
        if owner != branch:
            require(plans[owner]["final"] == decision["final"], key+" repeated lengths")
            result[branch] = result[owner]
            continue
        expected = [p._replace(delay=p.delay+extra) for p in target]
        paths = audit.check_paths(base, i)
        require(paths == expected and [p.delay for p in paths] == decision["final"], f"{base} expected terminal paths at shift {h1+extra}")
        bounds = audit.calibration(base/"threshold.tsv")
        require(bounds[0] == fixed, f"{base} old K2 transfer")
        if branch == "A00":
            for name in ("paths.tsv", "design.txt"):
                require((base/name).read_bytes() == (PRIOR/new/name).read_bytes(),
                        f"{base} {name} differs from {new}")
            require(bounds[1:] == new_bounds[1:], f"{base} new K2 differs from {new}")
        thresholds = fixed, bounds[3]
        trace, data, projected = observations(base/"trace.tsv", paths, gain, events, names,
                                              thresholds, calibration)
        actual = audit.calibrate({n: data[n][:, 4] for n in calibration}, i)
        theory = audit.calibrate({n: projected[n][1] for n in calibration}, i)
        error = max(abs(a-b) for a, b in zip(actual, theory, strict=True))
        require(actual == bounds[1:] and error <= TOL and (actual[2] == 1) == (theory[2] == 1),
                f"{base} K2 stored {bounds[1:]}, measured {actual}, calculated {theory}")
        if branch == "A00":
            result["matched_U05_09"] = compare_archive(new, events, tests, calibration, names, data)
        back, prior_data, _ = observations(base/"back.tsv", paths, previous, events, names, thresholds)
        if not extra:
            early_data = data, prior_data
            for name in ("design.txt", "paths.tsv", "threshold.tsv", "trace.tsv", "back.tsv"):
                saved = Path("../U05-10/work/series10")/key/"P"/name
                require(saved.read_bytes()==(base/name).read_bytes(), str(saved)+" P endpoint")
        else:
            same = bounds[3]==new_bounds[3]
            result["unchanged_k2"] += int(same)
            for x,y in zip((data, prior_data), early_data, strict=True):
                count, gap = translation(x, y, extra, same, key+" "+branch)
                result["translated_records"] += count
                result["translation_error"] = max(gap, result["translation_error"])
        result[branch] = dict(paths=paths, shift=h1+extra, bounds=bounds,
                              admitted=trace["admitted"], predicted_k2=theory, k2_error=error,
                              trace=trace, back=back, **shifted(base, paths, gain, events, corners, bounds[3]))
    return result


def summarize(models):
    structures = [r[k] for r in models.values() for k, owner in r["aliases"].items() if k == owner]
    groups = dict(before=[r["before"] for r in models.values()],
                  trace=[s["trace"] for s in structures], back=[s["back"] for s in structures])
    all_rows = [r for group in groups.values() for r in group]
    metrics = ("checked_trials", "first_checked", "checked_ticks", "prefix_ticks", "zone_ticks")
    totals = {k: sum(r[k] for r in all_rows) for k in metrics}
    maxima = {k: max(r[k] for r in all_rows) for k in
              ("max_abs_error", "max_subthreshold_error", "max_prefix_error")}
    counts = {g: {rule: {f: sum(r["counts"][rule][f] for r in group) for f in audit.FIELDS}
                  for rule in group[0]["counts"]} for g, group in groups.items()}
    refused = sum(not s["admitted"][1] for s in structures)
    require(totals["checked_trials"] == 14*len(structures) and
            totals["first_checked"] == 8*len(models)+16*(2*len(structures)-refused), "coverage")
    require(sum(s["shifted_trials"] for s in structures) == 8*(len(structures)-refused), "new records")
    return dict(ok=True, shifted_trials=sum(s["shifted_trials"] for s in structures),
                shifted_error=max(s["shifted_error"] for s in structures), checked_models=len(models), structures=len(structures),
                separate=len(structures)-len(models), refused_k2=refused,
                unchanged_k2=sum(r["unchanged_k2"] for r in models.values()),
                translated_records=sum(r["translated_records"] for r in models.values()),
                translation_error=max(r["translation_error"] for r in models.values()),
                matched_U05_09=sum(r["matched_U05_09"] for r in models.values()),
                max_k2_error=max(s["k2_error"] for s in structures), counts=counts, **totals, **maxima)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("ids", nargs="*", help="one or more Txxxx IDs for read-only partial checks")
    args = parser.parse_args()
    dest = args.root/"terminal.json"
    ids = args.ids or IDS
    require(len(set(ids)) == len(ids) and set(ids) <= set(IDS), "bad or repeated ID")
    if not args.ids:
        require(not dest.exists(), f"{dest} already exists")
    plans = json.loads(Path("domain/replay.json").read_text())
    require(plans["ok"] and not plans["active"], "integer decisions")
    models = {}
    for key in ids:
        try:
            models[key] = verify(args.root, key, plans["models"][key])
        except Exception as exc:
            raise ValueError(f"{key}: {exc}") from exc
    totals = summarize(models)
    totals["partial"] = bool(args.ids)
    if not args.ids:
        with dest.open("x", encoding="utf-8") as out:
            json.dump(dict(totals, models=models), out, indent=2, allow_nan=False)
            out.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main()
