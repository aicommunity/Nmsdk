"""Retrospective audit of the closed C6-C12 archives, with no simulation or refit.

Run from the directory containing C6, C7, C8, C8R, C8S, C9, C9R, C10,
C11 and C12. Redirect stdout to a semicolon-delimited CSV. Use only after
both test sets have been released. C8S includes the earlier C8R-D project.
The timing references read only source onsets through the indicated pulse.
They are diagnostic comparisons, not additional NeuroModeler classifiers.
"""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys

SERIES = "C6 C7 C8 C8R C8S C9 C9R C10 C11 C12".split()
FIELDS = (
    "series method attempt status binary_12 target_ticks d_min_ticks clean_target "
    "fp n_negative cold_equal latency_ms isolated_delta_ticks target_margin_pct "
    "nearest_negative_margin_pct threshold_source threshold measured_only_midpoint "
    "n_peaks_at_or_above_measured_midpoint matching_neg_2 matching_neg_3 "
    "lead_3_ms train_wall_s cpu_5_runs_s project_max_rss_kib raw_bytes "
    "same_second same_third"
).split()
WINDOW = struct.Struct(">ii5d")
SAMPLE = struct.Struct(">5d")
COUNT = 30001


def read(path):
    return json.loads(path.read_bytes())


def require(condition, context):
    if not condition:
        raise ValueError(context)


def verify_files(root):
    manifest = read(root / "manifest.json")
    for name, digest in manifest.items():
        path = root / name
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, path)
    return len(manifest)


def recordings(project, target, threshold, phase):
    """Read the recorded source, output and potential without importing archive code."""
    raw, = (project / "raw").glob("*.raw.gz")
    with gzip.open(raw, "rb") as stream:
        header = json.loads(stream.readline())
        require((header["samples"], header["frequency"]) == (COUNT, 20000), raw)
        for j in range(51 if phase == "train" else 1 if phase == "cold" else 11):
            stage, index, level, *_ = WINDOW.unpack(stream.read(WINDOW.size))
            require((stage, index) == (divmod(j, 17) if phase == "train" else (3, j)), raw)
            require(level == (threshold if stage else .99), raw)
            data = stream.read(COUNT * SAMPLE.size)
            require(len(data) == COUNT * SAMPLE.size, raw)
            inputs, spikes = [], []
            high_in = high_out = False
            early = late = -float("inf")
            for k, (_, source, out, voltage, h) in enumerate(SAMPLE.iter_unpack(data)):
                if h != level:
                    raise ValueError(raw)
                if source > 0 and not high_in:
                    inputs.append(k)
                if out > 0 and not high_out:
                    spikes.append(k)
                high_in, high_out = source > 0, out > 0
                if k < target[-1]:
                    if voltage > early:
                        early = voltage
                elif voltage > late:
                    late = voltage
            require(len(inputs) == 4 and inputs[0] == 20 and inputs[-1] == 520, raw)
            yield inputs, spikes, early, late, hashlib.sha256(data).hexdigest()
        require(not stream.read(1), raw)


def calibration(project, target, result):
    panel = []
    limit = -float("inf")
    for j, (inputs, spikes, early, late, _) in enumerate(
            recordings(project, target, result["threshold"], "train")):
        stage, index = divmod(j, 17)
        require((index == 0) == (inputs == target), project)
        expected = result["target"]["spikes"] if stage and index == 0 else []
        require(spikes == expected, project)
        if stage:
            require(panel[index] == inputs, project)
        else:
            panel.append(inputs)
            if index:
                limit = max(limit, early, late)
            else:
                before, upper = early, late
    require(len({tuple(p) for p in panel}) == 17, project)
    fit = result["model"]
    actual = (before, upper, limit)
    require(actual == (fit["early_max"], fit["late_max"], fit["foil_max"]), project)
    measured = max(before, limit)
    floor = fit.get("stability", {}).get("low", 0)
    require((result["lower"], result["upper"]) == (max(floor, measured), upper), project)
    require(result["threshold"] == (result["lower"] + upper) / 2, project)
    return panel, "training" if floor > measured else "measured", (measured + upper) / 2


def matches(onsets, target, index):
    stop = target[index] - target[0]
    observed = [k - onsets[0] for k in onsets if k - onsets[0] <= stop]
    return observed == [k - target[0] for k in target[:index + 1]]


def paired(root, method, result, table, target):
    jobs = root / "projects"
    train = method + "-train"
    binary = read(jobs / (train + ".json"))["binary"]
    panel, source, midpoint = calibration(jobs / train, target, result)
    h = result["threshold"]
    rows = []
    for phase in ("part0", "part1", "part2", "cold"):
        job = method + "-" + phase
        require(read(jobs / (job + ".json"))["binary"] == binary, job)
        rows.extend(recordings(jobs / job, target, h, phase))
    ti, = [i for i, v in enumerate(table) if v["group"] == "target"]
    require(len(rows) == 34 and rows[ti] == rows[-1] and result["cold_equal"], root)
    neg, peaks = [], []
    for j, (inputs, spikes, early, late, _) in enumerate(rows[:-1]):
        entry = table[j]
        require(inputs == list(map(int, entry["ticks"].split())), (root, j))
        require((inputs == target) == (j == ti), (root, j))
        require(json.loads(entry[method + "_spikes"]) == spikes, (root, method, j))
        require(max(early, late) == float(entry[method + "_peak"]), (root, method, j))
        if j != ti:
            require(inputs not in panel, (root, j))
            neg.append(tuple(inputs))
            peaks.append(max(early, late))
    require(len(set(neg)) == 32, root)
    pos = rows[ti][1]
    clean = len(pos) == 1 and pos[0] >= target[-1]
    fp = sum(bool(v[1]) for j, v in enumerate(rows[:-1]) if j != ti)
    require(fp == result["false_positives"] and pos == result["target"]["spikes"], root)
    distances = [max(abs(p[1]-target[1]), abs(p[2]-target[2])) for p in neg]
    require(sum(d <= 20 for d in distances) == 16, root)
    # Comparing a recorded potential with another midpoint does not establish
    # what the physical output would have been at a different threshold.
    values = [
        binary[:12], " ".join(map(str, target)), min(distances), int(clean), fp, len(neg),
        1, (pos[0]-target[-1])/20 if clean else "",
        result["model"].get("isolated_offset_ticks", ""),
        100*(result["upper"]-h)/h, 100*(h-max(peaks))/h, source, h, midpoint,
        sum(v >= midpoint for v in peaks),
        sum(matches(p, target, 1) for p in neg), sum(matches(p, target, 2) for p in neg),
        (target[3]-target[2])/20, result["costs"]["train"]["wall"], result["cpu"],
        result["peak_process_kib"], result["bytes"],
        sum(p[1] == target[1] for p in neg), sum(p[2] == target[2] for p in neg),
    ]
    return panel, neg, values


def main():
    report, unique = [], set()
    windows = files = 0
    for name in SERIES:
        root = Path(name)
        files += verify_files(root)
        attempt = "repeat" if name.endswith(("R", "S")) else "first"
        if name in ("C8", "C8R", "C9"):
            audit = read(root / "audit.json")
            for m in "DA":
                item = audit.get("methods", audit)[m]
                status = ("admitted (see C8S)" if item["admitted"]
                          else item.get("reason", item.get("error")))
                report.append([name, m, attempt, status] + [""] * (len(FIELDS)-4))
            continue
        r = root / "reader"
        q = read(r / "comparison.json")
        with (r / "pairs.csv").open(encoding="utf-8-sig") as file:
            table = list(csv.DictReader(file, delimiter=";"))
        require(len(table) == 33, root)
        for group, n in (("target", 1), ("near", 16), ("other", 16)):
            require(sum(v["group"] == group for v in table) == n, root)
        for m in "DA":
            panel, neg, values = paired(root, m, q[m], table, q["target"])
            if m == "D":
                reference = panel, neg
            require((panel, neg) == reference, root)
            unique.update(neg)
            windows += 51 + len(neg) + 2
            origin = "C8R" if name == "C8S" and m == "D" else attempt
            report.append([name, m, origin, "tested", *values])
    require(all(len(row) == len(FIELDS) for row in report), "columns")
    print(files, "manifest entries verified", file=sys.stderr)
    print(windows, "windows verified", file=sys.stderr)
    print(len(unique), "distinct negative inputs", file=sys.stderr)
    out = csv.writer(sys.stdout, delimiter=";", lineterminator="\n")
    out.writerows([FIELDS, *report])


if __name__ == "__main__":
    main()
