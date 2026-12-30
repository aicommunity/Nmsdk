"""Paired teaching, then sealed evaluation. Each mode starts at the same parent."""
import json
import gzip
from multiprocessing import Pool
from pathlib import Path
import sys
import time
from samples import trials, examples, demonstration
from physical import initial, bounds, edit, fit, size, measure, TOL

OLD_TEST = {"old", "oldshift", "absent", "oldlate"}


def candidate(graph, cal, log, train, parent, start, test):
    # No test response may affect a decision. A failure restores the parent.
    accept = cal["theta"] > 0
    chosen, theta = (graph, cal["theta"]) if accept else (parent, start["theta"])
    final = measure(chosen, test, theta)
    errors = set(final["errors"])
    previous = measure(graph, test, start["theta"])
    value = cal["theta"] if accept else start["theta"]
    return dict(graph=graph, cal=cal, probes=log, admitted=accept,
                retained=not OLD_TEST.intersection(errors),
                solved=accept and not errors, final=final, previous=previous,
                size=size(graph), committed=size(chosen), presentations=len(log)+2*len(train),
                fixed_old=not OLD_TEST.intersection(previous["errors"]),
                fixed_all=not previous["errors"],
                delicate=abs(cal["hi"]-cal["lo"]) <= 2*TOL)


def setup(old, stage, veto):
    addr = 12 if stage == 3 else 401
    base, train, test = trials(old, addr, veto)
    parent, steps = initial(old)
    start = bounds(parent, base)
    assert start["theta"] > 0
    # Trigger the candidate only after measuring the error on the new pair.
    teaching_response = measure(parent, train, start["theta"])
    assert ("both" if veto else "new") in teaching_response["errors"]
    added = set((a, t) for a, times in train["new"][0].items() for t in times)-set(old)
    assert added == {(addr, old[1][1])}
    plans = {"N": (parent, bounds(parent, train), [])}
    if stage == 1:
        modes = "D"
        lag = old[-1][1]-old[1][1]
        for name, d in (("ready", lag+1), ("unit", 1)):
            graph = edit(parent, old, "D", addr, d)
            plans[name] = graph, bounds(graph, train), []
    elif stage == 2:
        modes = "DSB"
    else:
        assert stage == 3
        modes = "SX"
        # Deliver the same existing signal to a second synapse without
        # growing its own time-adjusted axonal tail.
        d = next(p[4] for p in parent[0] if p[0] == addr)
        graph = edit(parent, old, "S", addr, d)
        plans["copy"] = graph, bounds(graph, train), []
    for mode in modes:
        plans[mode] = fit(parent, old, train, mode, addr)
    if stage == 1:
        assert plans["D"][:2] == plans["ready"][:2]
    if stage == 3:
        assert plans["S"][1] == plans["X"][1]
    return parent, start, steps, plans, train, test, teaching_response


def study(old, stage, veto):
    parent, start, steps, plans, train, test, pre = setup(old, stage, veto)
    records = {name: candidate(*plan, train, parent, start, test)
               for name, plan in plans.items()}
    for name in ("ready", "unit", "D"):
        if name not in records:
            continue
        r = records[name]
        # Distinguish the effect of an empty additional soma compartment.
        factor = len(old)/(len(old)+1)
        rescaled = measure(r["graph"], test, start["theta"]*factor)
        r["scaled"] = not OLD_TEST.intersection(rescaled["errors"])
        if veto:
            r["gap"] = r["cal"]["peaks"]["both"][1]-r["cal"]["peaks"]["old"][0]
    return dict(start=start, original=parent, steps=steps, before=pre, records=records,
                labels={k: label for k, (_, label) in test.items()})


def run(job):
    group, stage, i, tag, times = job
    t = time.process_time()
    old = demonstration(tag, times)
    task = dict(index=i, tag=tag, old=old, normal=study(old, stage, False),
                veto=study(old, stage, True))
    task["seconds"] = time.process_time()-t
    with gzip.open(f"work/{group}/{i:03}-{tag}.json.gz", "xt") as f:
        json.dump(task, f, allow_nan=False)
    return task["seconds"]


def load(group, i, tag):
    with gzip.open(f"work/{group}/{i:03}-{tag}.json.gz") as f:
        return json.load(f)


if __name__ == "__main__":
    group, stage = sys.argv[1:3]
    assert group in ("dev", "tune", f"part{int(stage):02}")
    Path("work", group).mkdir()
    with Pool(int(sys.argv[3])) as pool:
        timings = list(pool.imap_unordered(run, [(group, int(stage), *a) for a in examples(group)]))
    print(len(timings), sum(timings), min(timings), max(timings))
