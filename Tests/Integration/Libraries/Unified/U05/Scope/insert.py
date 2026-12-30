"""Prespecified secondary diagnostic for U05.20 after completing U05.19.

An extra event early enough to precede a correct decision. No recalibration.
"""
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path
import sys
from cases import inputs, SIZES
from report import read
from score import MODES, TOL, first, predict
from validate import design, row, verify


def shifted(task, empty):
    lines = inputs(task)[0]["center"]
    address, first_tick = task[1][0]
    target = max(lines) if empty else address
    if empty:
        assert not lines[target]
    lines[target].insert(0 if empty else 1, first_tick+32)
    assert all(v-u > 20 for ts in lines.values() for u, v in zip(ts, ts[1:]))
    return lines


def evaluate(job):
    ix, family, tasks = job
    out = []
    for tag in family:
        for empty in ([False, True] if tag == "E01" else [False]):
            new = shifted(tasks[tag], empty)
            for mode in MODES:
                r = family[tag]["modes"][mode]
                k = r["K1"]
                if not k["admitted"]:
                    continue
                v = predict(r["steps"][-1], new)
                th = k["bounds"][2]
                answer = first(v, th)
                stable = (first(v, th+TOL) >= 0) == (first(v, th-TOL) >= 0)
                if empty:
                    assert answer == k["ticks"]["center"]
                out.append((ix, tag, mode, empty, k["ok"], answer, stable, float(v.max()-th)))
    return out


def main(action):
    folder = Path("work/insert-removal")
    examples = list(map(json.loads, Path("protocol/data/removal.jsonl").read_text().splitlines()))
    families = read("removal")
    if action == "calculate":
        jobs = zip(range(SIZES["removal"]), families, examples, strict=True)
        with Pool(10) as pool, open("work/insert.jsonl", "x") as f:
            for outputs in pool.imap(evaluate, jobs):
                for record in outputs:
                    print(json.dumps(record), file=f)
        return
    if action == "prepare":
        folder.mkdir()
    stats = {}
    for line in Path("work/insert.jsonl").read_text().splitlines():
        ix, tag, mode, empty, solved, answer, stable, margin = json.loads(line)
        for group in (tag, "all"):
            c = stats.setdefault(group+"-"+mode+("-empty" if empty else ""), Counter())
            c["admitted"] += 1
            c["false"] += answer >= 0
            c["solved"] += solved
            c["retained"] += solved and answer < 0
            c["sensitive"] += not stable
        if ix or not (mode == "A" or mode in "FHDS" and tag == "P03"):
            continue
        r = families[ix][tag]["modes"][mode]
        paths = r["steps"][-1]
        data = shifted(examples[ix][tag], empty)
        name = f"001-{tag}-{mode}"+("-empty" if empty else "")
        spec = design(mode, data, paths)
        trials = [("insert", r["K1"]["bounds"][2], data)]
        text = spec+"\n"+" ".join(map(str, [len(data), *data]))+"\n"+row(*trials[0])+"\n"
        if action == "prepare":
            with (folder/(name+".txt")).open("x") as f:
                f.write(text)
        else:
            assert action == "verify" and (folder/(name+".txt")).read_text() == text
            verify(folder/name, paths, trials, [], spec)
    if action == "verify":
        with open("work/insert.json", "x") as f:
            json.dump(stats, f, indent=1)
    for k, v in stats.items():
        if k.startswith("all-") or k == "P03-A":
            print(k, dict(v))


if __name__ == "__main__":
    main(sys.argv[1])
