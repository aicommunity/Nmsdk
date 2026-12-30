"""First-event experiment. No shared fitting or information from other targets."""
import gzip
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from cases import inputs
from growth import grow
from equations import soma_response, TICKS

MODES = "IFCDSBRAH"
TOL = 1e-10
POS = ("origin", "near", "mixed")


def levels(ts):
    result = bytearray(TICKS)
    for t in ts:
        result[t:t+20] = bytes([1])*20
    return bytes(result)


def predict(paths, lines):
    sources = {a: levels(ts) for a, ts in lines.items()}
    row = np.zeros(TICKS)
    for a, lag, length, contacts, delay in paths:
        if lines[a]:
            v = soma_response(sources[a], length, contacts)
            row[delay:] += v[:TICKS-delay]
    row /= len(paths)
    assert np.isfinite(row).all() and row.max() < 1.
    return row


def last(lines):
    return max(t for ts in lines.values() for t in ts)


def peaks(row, t):
    return (float(row[t:t+501].max()), float(max(row[:t].max(), row[t+501:].max())))


def calibration(waves, train):
    inside, outside = peaks(waves["center"], last(train["center"]))
    low = max([outside]+[float(waves[k].max()) for k in train
                         if k == "quiet" or k.startswith("line")])
    omit = max([low]+[float(waves[k].max()) for k in train if k.startswith("omit")])
    edges = [peaks(waves[k], last(train[k])) for k in train if k.startswith("edge")]
    lo = max([omit]+[pair[1] for pair in edges])
    hi = min([inside]+[pair[0] for pair in edges])
    mid = .5*omit+.5*inside
    return dict(K0=(low, inside, .5*low+.5*inside), K1=(omit, inside, mid),
                K2=(lo, hi, min(mid, hi-(hi-lo)/32)))


def first(row, th):
    mask = row >= th
    return int(mask.argmax()) if mask.any() else -1


def evaluate(waves, learn, test, bounds):
    lo, hi, th = bounds
    eligible = lo < th < hi
    ticks, sensitive = {}, []
    if eligible:
        for k in ("center", *test):
            row = waves[k]
            ticks[k] = first(row, th)
            if first(row, th-TOL) != first(row, th+TOL):
                sensitive.append(k)
    positive = {k: last(test[k]) for k in POS}
    misses = [k for k, t in positive.items() if not t <= ticks.get(k, -1) <= t+500]
    false = [k for k in test if k not in POS and ticks.get(k, -1) >= 0]
    core = [k for k in false if k not in ("extra", "empty")]
    center = last(learn["center"])
    repeat = center <= ticks.get("center", -1) <= center+500
    assert repeat == eligible
    margin = min([min(peaks(waves[k], t)[0]-th, th-peaks(waves[k], t)[1])
                  for k, t in positive.items()] +
                 [th-float(waves[k].max()) for k in test if k not in (*POS, "empty", "extra")])
    return dict(ok=repeat and not misses and not core, full=repeat and not misses and not false,
                admitted=eligible, errors=false, missed=misses, ticks=ticks, bounds=bounds,
                margin=margin if eligible else None, sensitive=sensitive,
                uncertain=min(abs(hi-th), abs(th-lo)) <= TOL)


def cost(initial, steps):
    states = np.array([initial]+steps, dtype=int)[:, :, 2:]
    delta = np.diff(states, axis=0)
    sizes = states.sum(axis=1)
    return dict(probes=len(steps), tried=len({tuple(map(tuple, p)) for p in [initial]+steps[:-1]}),
                size=sizes[-1].tolist(), maximum=sizes.max(axis=0).tolist(),
                add=delta.clip(min=0).sum(axis=(0, 1)).tolist(),
                remove=(-delta).clip(min=0).sum(axis=(0, 1)).tolist())


def cuts(mode, paths):
    for name, modes, component in (("unit", "SRH", 3), ("equal", "AH", 4), ("short", "H", 2)):
        if mode in modes:
            yield name, [(*p[:component], 1, *p[component+1:]) for p in paths]


def measure(task, ablate=False):
    learn, test = inputs(task)
    lines = learn["center"]
    out = {}
    responses = {}

    def record(paths):
        key = tuple(paths)
        if key not in responses:
            waves = {k: predict(paths, x) for k, x in learn.items()}
            bounds = calibration(waves, learn)
            # K0/K1 exclude the unused controls from their information and cost.
            waves.update({k: predict(paths, x) for k, x in test.items()})
            responses[key] = waves, bounds
        return responses[key]

    for mode in MODES:
        paths, steps, reasons = grow(mode, lines)
        init = [(a, lag, 1+(lag+2)//4 if mode in "FRB" else 1, 1, int(mode in "AH"))
                for a, lag, *_ in paths]
        waves, bounds = record(paths)
        result = {k: evaluate(waves, learn, test, b) for k, b in bounds.items()}
        result.update(initial=init, steps=steps, reasons=reasons, cost=cost(init, steps))
        out[mode] = result
        if ablate:
            for name, fixed in cuts(mode, paths):
                alt, cal = record(fixed)
                result[name] = dict(K1=evaluate(alt, learn, test, cal["K1"]))
                lo, hi, th = bounds["K1"]
                if lo < th < hi:
                    result[name]["frozen"] = {k: first(alt[k], th) for k in ("center", *test)}
    assert out["I"]["K1"] == out["C"]["K1"]
    return dict(n=len(task[1]), k=task[0], prices=[len(learn)-2-len(task[1]), len(learn)-2, len(learn)],
                target={k: last(test[k]) for k in POS}, negatives=[k for k in test if k not in POS],
                modes=out)


def run(job):
    group, idx, tasks = job
    start = time.process_time()
    scored = {tag: measure(task, group == "removal") for tag, task in tasks.items()}
    for mode in MODES:
        for key in ("K0", "K1", "K2"):
            a, b = [scored[tag]["modes"][mode][key] for tag in ("P03", "E01")]
            assert a["bounds"] == b["bounds"]
            assert all(b["ticks"][k] == v for k, v in a["ticks"].items())
            if b["admitted"]:
                assert b["ticks"]["empty"] == b["ticks"]["center"]
        # Relabel physical ports consistently on a full target and all controls.
        count, events = tasks["P06"]
        ids = sorted({a for a, t in events})
        perm = dict(zip(ids, reversed(ids)))
        lines = inputs(tasks["P06"])[0]["center"]
        alt = {perm[a]: x for a, x in lines.items()}
        paths = grow(mode, alt)[0]
        expected = sorted((perm[a], *rest) for a, *rest in scored["P06"]["modes"][mode]["steps"][-1])
        assert paths == expected
        for seq in inputs(tasks["P06"]):
            for k, data in seq.items():
                reference = predict(scored["P06"]["modes"][mode]["steps"][-1], data)
                renamed = predict(paths, {perm[a]: ts for a, ts in data.items()})
                assert np.max(np.abs(reference-renamed)) < TOL
    duration = time.process_time()-start
    with gzip.open(f"work/{group}/{idx:03}.json.gz", "xt") as f:
        json.dump(dict(index=idx, seconds=duration, tasks=scored), f, allow_nan=False)
    return idx, duration


if __name__ == "__main__":
    group = sys.argv[1]
    folder = Path("work")/group
    folder.mkdir()
    with Pool(int(sys.argv[2])) as pool:
        jobs = [(group, i, json.loads(line)) for i, line in enumerate(
            Path(f"protocol/data/{group}.jsonl").read_text().splitlines(), 1)]
        for idx, cpu in pool.imap_unordered(run, jobs):
            print(idx, round(cpu, 4), flush=True)
