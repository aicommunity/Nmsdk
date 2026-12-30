"""Write cold native designs on X99 and compare the records returned from M40."""
from pathlib import Path
import numpy as np
import sys
from physical import predict, first, TOL
from samples import trials, examples, demonstration
from trial import setup, load


def render(graph, lines):
    paths, op = graph
    return [" ".join(map(str, op)),
            " ".join(map(str, ["U05V1", "A", len(lines), *lines, len(paths),
                               *(x for row in paths for x in row)]))]


def process(action, folder, key, graph, seq):
    head = render(graph, seq[0][2])
    records = [" ".join(map(str, [name, th, *(v for ts in lines.values() for v in (len(ts), *ts))]))
               for name, th, lines in seq]
    schema = " ".join(map(str, [len(seq[0][2]), *seq[0][2]]))
    text = "\n".join(head+[schema]+records)+"\n"
    inp = folder/(key+".txt")
    if action == "prepare":
        with inp.open("x") as f:
            f.write(text)
        return
    assert action == "verify" and inp.read_text() == text
    dst = folder/key
    assert (dst/"final.txt").read_text().splitlines() == head
    values = np.loadtxt(dst/"trace.tsv", dtype=str, skiprows=1).reshape(-1, 1600, 4)
    worst, fired, extra = 0., 0, 0
    for (name, th, lines), samples in zip(seq, values, strict=True):
        assert np.all(samples[:, 0] == name)
        assert np.array_equal(samples[:, 1].astype(int), np.arange(1600))
        v = predict(graph, lines)
        expected = first(v, th)
        out = samples[:, 3].astype(float)
        assert np.all((out == 0) | (out == 1))
        actual = first(out, .5)
        assert actual == expected, (key, name, actual, expected, v.max(), th)
        end = 1600 if expected < 0 else expected+1
        err = float(np.max(np.abs(v[:end]-samples[:end, 2].astype(float))))
        assert err < TOL, (key, name, err)
        worst = max(worst, err)
        fired += int(actual >= 0)
        extra += int(np.count_nonzero(np.diff(np.r_[0., out]) > 0))-int(actual >= 0)
    print(key, len(seq), fired, extra, worst)


def selected(group):
    if group == "dev":
        for stage, mode in [(1, "N"), (1, "D"), (2, "S"), (2, "B"), (3, "X")]:
            old = demonstration("four", next(examples(group))[2])
            parent, base, steps, plans, train, test, pre = setup(old, stage, False)
            g, cal, trace = plans[mode]
            yield f"{mode}01", g, cal["theta"] or base["theta"], train, test
        return
    stage = int(group[-2:])
    seen = set()
    for i, tag, times in examples(group):
        data = load(group, i, tag)["normal"]
        old = demonstration(tag, times)
        _, train, test = trials(old, 12 if stage == 3 else 401)
        for name, r in data["records"].items():
            if name == "ready" or (name == "N" and stage != 1):
                continue
            category = (name, r["admitted"], r["solved"])
            choose = category not in seen or i == 1
            seen.add(category)
            if choose:
                yield f"{name}-{tag}-{i:03}", r["graph"], r["cal"]["theta"] or data["start"]["theta"], train, test


def main(action, group):
    folder = Path("work", "native-"+group)
    if action == "prepare":
        folder.mkdir()
    for key, graph, theta, train, test in selected(group):
        seq = [(k, 1., train[k][0]) for k in ("old", "new", "both", "omit01")]
        seq += [("fire"+k, theta, x) for k, (x, y) in test.items()]
        process(action, folder, key, graph, seq)
        if "six-001" in key:
            process(action, folder, key+"-cold", graph, seq[:2]+seq[4:5]+seq[8:9])


if __name__ == "__main__":
    main(*sys.argv[1:])
