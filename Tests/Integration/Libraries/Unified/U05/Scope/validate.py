"""Prepare native examples on X99 and compare the returned active recordings."""
import sys
import gzip
import json
from pathlib import Path
import numpy as np
from cases import inputs, SIZES, SHAPES
from score import MODES, TOL, first, predict, cuts


def design(m, ids, paths):
    # B & C are removal controls, loaded as fixed physical S structures.
    return " ".join(map(str, ["U05V1", "S" if m in "BC" else m, len(ids), *ids,
                              len(paths), *(v for p in paths for v in p)]))


def row(k, th, lines):
    return " ".join(map(str, [k, th, *(v for ts in lines.values() for v in (len(ts), *ts))]))


def select(group, data):
    if group == "dev":
        return [(1, "P03", "S", ""), (1, "E01", "A", ""), (1, "P06", "H", "")]
    chosen = [(1, "P03", m, "") for m in MODES]
    chosen.extend((1, tag, "ASHD"[i % 4], "") for i, tag in enumerate(SHAPES) if tag != "P03")
    if group == "removal":
        for m in MODES:
            chosen.extend((1, "P03", m, k) for k, _ in cuts(m, []))
    represented = set()
    for i, tasks in enumerate(data, 1):
        for tag, task in tasks.items():
            for m, r in task["modes"].items():
                result = r["K1"]
                kind = ("refused" if not result["admitted"] else
                        "ok" if result["ok"] else "failed")
                if (m, kind) not in represented:
                    represented.add((m, kind))
                    chosen.append((i, tag, m, ""))
    return list(dict.fromkeys(chosen))


def verify(folder, paths, trials, steps, final):
    assert (folder/"final.txt").read_text().splitlines() == [final], folder
    assert (folder/"steps.txt").read_text().splitlines() == steps, folder
    values = np.loadtxt(folder/"trace.tsv", skiprows=1, dtype=str)
    assert values.shape == (len(trials)*1600, 4)
    worst, extras, firing = 0., 0, 0
    for (name, th, lines), samples in zip(trials, values.reshape(-1, 1600, 4), strict=True):
        assert np.all(samples[:, 0] == name)
        assert np.array_equal(samples[:, 1].astype(int), np.arange(1600))
        v = predict(paths, lines)
        expected = first(v, th)
        out = samples[:, 3].astype(float)
        assert np.all((out == 0) | (out == 1))
        assert first(out, .5) == expected, (folder, name, first(out, .5), expected)
        end = 1600 if expected < 0 else expected+1
        err = float(np.max(np.abs(samples[:end, 2].astype(float)-v[:end])))
        assert err < TOL, (folder, name, err)
        worst = max(worst, err)
        firing += int(expected >= 0)
        extras += int(np.count_nonzero(np.diff(np.r_[0., out]) > 0)) - int(expected >= 0)
    print(folder.name, len(steps), len(trials), firing, extras, worst)


def main(action, group):
    data = [json.load(gzip.open(f"work/{group}/{i:03}.json.gz"))["tasks"] for i in range(1, SIZES[group]+1)]
    examples = list(map(json.loads, Path(f"protocol/data/{group}.jsonl").read_text().splitlines()))
    root = Path("work")/("native-"+group)
    if action == "prepare":
        root.mkdir()
    for i, tag, m, cut in select(group, data):
        res = data[i-1][tag]["modes"][m]
        learn, test = inputs(examples[i-1][tag])
        lines = learn["center"]
        paths = res["steps"][-1]
        decision = res["K1"]
        if cut:
            paths = dict(cuts(m, paths))[cut]
            decision = res[cut]["K1"]
        th = decision["bounds"][2] if decision["admitted"] else 1.
        final = design(m, lines, paths)
        trials = [("center", th, lines), ("reference", 1., lines)]
        trials += [(k, th, seq) for k, seq in test.items()]
        name = f"{i:03}-{tag}-{m}"+("-"+cut if cut else "")
        train = m not in "BC" and not cut
        for cold in ([False, True] if train else [True]):
            prefix = name+("-cold" if cold else "-growth")
            steps = [] if cold else [design(m, lines, p) for p in res["steps"]]
            records = trials if not (train and cold) else trials[:2]
            spec = [final if cold else m, " ".join(map(str, [len(lines), *lines]))]
            spec.extend(row(*trial) for trial in records)
            content = "\n".join(spec)+"\n"
            path = root/(prefix+".txt")
            if action == "prepare":
                with path.open("x") as f:
                    f.write(content)
            else:
                assert action == "verify" and path.read_text() == content
                verify(root/prefix, paths, records, steps, final)


if __name__ == "__main__":
    main(*sys.argv[1:])
