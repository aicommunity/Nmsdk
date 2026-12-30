"""Paired retention test after growing exactly the same new synapse."""
from joint import propose
from local import protect
from physical import predict, first, measure
from study import setup, arrivals, graph, score, oracle

EPISODES = ("old", "new", "both")
ROLES = ("replacement", "together")


def evidence(extra, peer, spike):
    active = protect(0, extra)
    separate = protect(2, extra, peer)
    # With no usable mark, the two mark-dependent policies abstain from deletion.
    if spike < 0:
        return dict(activity=active, precedes=True, separate=separate, marked=True)
    near = [t for t in extra if 0 <= spike-t <= 48]
    return dict(activity=active, precedes=protect(1, extra, discharge=spike),
                separate=separate, marked=protect(2, near, peer))


def decide(events):
    result = dict(stay=True, cut=False)
    for name in events["old"]["evidence"]:
        result[name] = any(events[k]["evidence"][name] for k in EPISODES)
    result["limited"] = any(events[k]["evidence"]["marked"] for k in ("old", "both"))
    return result


def observe(parent, grown, env):
    _, slot, address, delay, _ = grown[1]
    a, _, _, _, d = parent[0][slot]
    signals = {}
    for name in EPISODES:
        lines = env["train"][name][0]
        extra = arrivals(lines[address], delay)
        peer = arrivals(lines[a], d)
        spike = first(predict(grown, lines), env["theta"])
        signals[name] = dict(extra=extra, peer=peer, spike=spike,
                             evidence=evidence(extra, peer, spike))
    votes = decide(signals)
    # Counterfactual assessment with the same threshold on TRAINING ONLY.
    unplugged = measure(parent, env["train"], env["theta"])
    votes["global"] = bool(unplugged["errors"])
    return dict(signals=signals, keep=votes, cost=len(env["train"]))


def removal(task, source):
    envs = {role:setup(task, source, role == "together") for role in ROLES}
    env = envs["replacement"]
    parent, train = env["parent"], env["train"]
    slot, port, delay, learning = propose(parent, train["old"][0], train["new"][0],
                                          task["order"], env["spike"])
    grown = graph(parent, slot, port, delay)
    assert grown[1][0] == "S", "no connection to study"
    roles = {}
    for role, current in envs.items():
        assert current["parent"] == parent and current["theta"] == env["theta"]
        roles[role] = observe(parent, grown, current)
    for k in EPISODES:
        left, right = (roles[r]["signals"][k] for r in ROLES)
        assert left["extra"] == right["extra"]
        if k != "new":
            assert left == right
    # Freeze all decisions in both roles before scoring either one.
    for role, current in envs.items():
        roles[role]["stay"] = score(current, grown)
        roles[role]["cut"] = score(current, parent)
    j, target = oracle(task, env)
    return dict(parent=parent, op=grown[1], theta=env["theta"], learning=learning,
                matched=(slot, port, delay) == (j, task[source], target), roles=roles)
