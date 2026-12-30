"""Interventions on a frozen U06 parent. Never identify a target from the controls."""
import gzip
import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time
from families import examples, trials
from local import change
from physical import initial, bounds, predict, first, measure, size, site

OLD = {"old", "absent", "oldlate", "origin"}


def setup(task, source, redundant=False):
    old, core, teach, test = trials(task, source, redundant)
    parent, steps = initial(old)
    start = bounds(parent, core)
    theta = start["theta"]
    assert theta > 0
    spike = first(predict(parent, teach["old"][0]), theta)
    assert spike >= 0
    return dict(parent=parent, theta=theta, spike=spike, old=old,
                train=teach, test=test, initial_steps=steps)


def oracle(task, env):
    index = site(env["parent"], env["old"], task["pos"])
    return index, env["parent"][0][index][4]


def shifted(data, delta):
    return {a: [x+delta for x in ts] for a, ts in data.items()}


def arrivals(stream, delay):
    return [t+delay for t in stream]


def votes(parent, earlier, current, discharge=-1):
    rows = []
    for a, _, _, _, delay in parent[0]:
        before, after = arrivals(earlier[a], delay), arrivals(current[a], delay)
        v = change(before, after, discharge)
        # Translating a local record and the optional feedback together
        # must preserve the vote. No address or event ordinal is supplied.
        replay = change([t+11 for t in before], [t+11 for t in after],
                        discharge+11 if discharge >= 0 else -1)
        assert v["vote"] == replay["vote"] and v["drift"] == replay["drift"]
        assert replay["tick"] == (v["tick"]+11 if v["tick"] >= 0 else -1)
        rows.append(v)
    return rows


def select(rows, order):
    candidates = [i for i in order if rows[i]["vote"]]
    return candidates[0] if candidates else None, candidates


def graph(parent, slot, addr, d):
    if slot is None or addr is None or d is None:
        return parent
    return parent[0], ("S", slot, addr, d, 0)


def score(env, design, **metadata):
    th = env["theta"]
    learned = measure(design, env["train"], th)
    check = measure(design, env["test"], th)
    errors = set(check["errors"])
    labels = env["test"]
    return dict(op=design[1], size=size(design), train=learned, test=check,
                train_ok=not learned["errors"], ok=not learned["errors"] and not errors,
                retained=not OLD.intersection(errors), misses=sum(labels[k][1] for k in errors),
                false=sum(not labels[k][1] for k in errors), **metadata)


def place(task, source):
    env = setup(task, source)
    parent, train = env["parent"], env["train"]
    addr, order = task[source], task["order"]
    target, d = oracle(task, env)
    local = votes(parent, train["old"][0], train["new"][0])
    tagged = votes(parent, train["old"][0], train["new"][0], env["spike"])
    lost, tied = select(local, order)
    picked, marked = select(tagged, order)
    assert target in tied and len(tied) == sum(p[0] == parent[0][target][0] for p in parent[0])
    # Deliberately force the wrong site. If possible use the same old address.
    wrong = next((i for i in tied if i != target), next(i for i in order if i != target))
    proposals = dict(known=(target,d), memory=(lost,d), marked=(picked,d),
                     blind=(order[0],d), wrong=(wrong,d), mistimed=(target,d+40),
                     absent=(None,None))
    records = {}
    for key, (slot, delay) in proposals.items():
        records[key] = score(env, graph(parent, slot, addr, delay),
                             exact=slot == target, aligned=delay == d,
                             submitted=slot is not None, probes=0)
    return dict(parent=parent, theta=env["theta"], spike=env["spike"], target=target,
                delay=d, votes=local, tagged=tagged, tied=tied, marked=marked, records=records)


def path(group, i, tag):
    return Path("work",group,f"{i:03}-{tag}.json.gz")


def read(group, i, tag):
    with gzip.open(path(group,i,tag)) as f:
        return json.load(f)


def run(job):
    group, i, tag, task, number = job
    if number == 1:
        study = place
    elif number == 2:
        from timing import timing as study
    elif number == 3:
        from joint import joint as study
    else:
        assert number == 4
        from removal import removal as study
    start = time.process_time()
    results = {source: study(task, source) for source in ("blank", "busy")}
    with gzip.open(path(group,i,tag), "xt") as f:
        json.dump(results, f, allow_nan=False)
    return time.process_time()-start


if __name__ == "__main__":
    group = sys.argv[1]
    n = 1 if group in ("dev","tune") else int(group[-2:])
    Path("work",group).mkdir()
    with Pool(int(sys.argv[2])) as pool:
        timings = list(pool.imap_unordered(run, [(group,*job,n) for job in examples(group)]))
    print(len(timings),sum(timings),min(timings),max(timings))
