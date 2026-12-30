"""Forward growth and protected removal; extra controls only for part04."""
import gzip
import json
from pathlib import Path
from multiprocessing import Pool
import sys
from samples import demonstration, examples, trials
from physical import initial, measure, bounds, policy, edit, fit, size
from trial import setup


def delayed(train, tick):
    waves = dict(train)
    for k, (lines, label) in train.items():
        data = {a: [t+5*(t == tick) for t in ts] for a, ts in lines.items()}
        waves["check_"+k] = data, label
    return waves


def reduced(graph, address):
    paths, op = graph
    out = [p for p in paths if p[0] != address]
    assert len(out) == len(paths)-1
    return out, op


def authorize(parent, child, limits):
    delta = [a-b for a, b in zip(size(parent), size(child), strict=True)]
    assert min(delta) >= 0 and sum(delta) > 0
    ok = policy.prune(limits["lo"], limits["hi"], delta[2], delta[1], delta[3])
    assert ok == int(limits["theta"] > 0)
    return bool(ok)


def sequential(old):
    base, train1, test1 = trials(old)
    _, train2, test2 = trials(old, second=True)
    root, steps = initial(old)
    start = bounds(root, base)
    assert start["theta"] and "new" in measure(root, train1, start["theta"])["errors"]
    first, one, log1 = fit(root, old, train1, "D", 401)
    assert one["theta"] and "next" in measure(first, train2, one["theta"])["errors"]
    second, two, log2 = fit(first, old, train2, "D", 527, len(old)-2)
    assert two["theta"]
    # Extra right branch for an explicitly controlled redundancy test.
    extra = edit(second, old, "D", 401, log1[-1][0]+80, offset=80)
    rich = bounds(extra, train2)
    choices = {"root": (root, start), "one": (first, one), "two": (second, two),
               "extra": (extra, rich)}
    ops = {}
    if rich["theta"]:
        child = (list(extra[0]), extra[1])
        child[0].remove(next(p for p in child[0] if p[0] == 401 and p[4] == log1[-1][0]+80))
        assert child == second
        limits = bounds(child, train2)
        assert authorize(extra, child, limits) and two == limits
        choices["clean"] = child, limits
        ops["clean"] = True
    else:
        choices["clean"] = second, two
        ops["clean"] = False
    current, threshold = choices["clean"]
    for name, addr in (("loss01", 401), ("loss02", 527)):
        child = reduced(current, addr)
        limits = bounds(child, train2)
        ops[name] = authorize(current, child, limits)
        choices[name] = child, limits
        if ops[name]:
            current, threshold = child, limits
        choices["undo"+name[-2:]] = current, threshold
    # Never use the following observations in any of the interventions.
    measured = {}
    for key, (graph, lim) in choices.items():
        theta = lim["theta"] or two["theta"]
        measured[key] = dict(graph=graph, bounds=lim, size=size(graph), tested=theta,
                             result=measure(graph, test2, theta))
    prior = {k: (v, p) for k, (v, p) in test2.items() if k in test1}
    assert prior == test1
    return dict(models=measured, ops=ops, trace=[steps, log1, log2],
                train_size=[len(base), len(train1), len(train2)])


def active(old):
    parent, start, steps, plans, train, test, pre = setup(old, 3, False)
    branch, installed, log = plans["X"]
    assert installed["theta"]
    ordinary = bounds(parent, train)
    assert ordinary == plans["N"][1]
    harder = delayed(train, old[-1][1])
    protected = bounds(parent, harder)
    # The unshifted repeated batch is identical; compute a second pass.
    batch = {**train, **{"again_"+k: item for k, item in train.items()}}
    repeated = bounds(parent, batch)
    assert repeated["theta"] == ordinary["theta"]
    assert len(batch) == len(harder)
    choices = {"stay": (branch, installed), "force": (parent, start)}
    decisions = {}
    for name, candidate in (("plain", repeated), ("shift", protected)):
        take = authorize(branch, parent, candidate)
        decisions[name] = dict(delete=take, bounds=candidate)
        choices[name] = (parent, candidate) if take else (branch, installed)
    measured = {}
    for name, (graph, cal) in choices.items():
        measured[name] = dict(graph=graph, tested=cal["theta"], size=size(graph),
                              result=measure(graph, test, cal["theta"]))
    return dict(models=measured, decisions=decisions, log=log, training=len(batch))


def study(job):
    folder, idx, tag, times = job
    old = demonstration(tag, times)
    result = dict(old=old, chain=sequential(old), active=active(old))
    with gzip.open(folder/f"{idx:03}-{tag}.json.gz", "xt") as f:
        json.dump(result, f, allow_nan=False)
    return 1


def main(group):
    assert group in ("dev", "part04")
    folder = Path("work", "chain-"+group)
    folder.mkdir()
    with Pool(12) as pool:
        print(sum(pool.imap_unordered(study, [(folder, *args) for args in examples(group)])))


if __name__ == "__main__":
    main(sys.argv[1])
