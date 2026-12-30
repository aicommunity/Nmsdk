"""U07.02. Fixed site. Receive only a local pair, a sign, or a bit."""
from physical import fit, first, predict, TOL
from local import change, grow
from study import graph, setup, oracle, score, arrivals


def timing(task, source):
    env = setup(task, source)
    parent, train = env["parent"], env["train"]
    addr = task[source]
    index, ideal = oracle(task, env)
    target = task["pos"]
    old, new = train["old"][0], train["new"][0]
    a, _, _, _, old_delay = parent[0][index]
    witness = change(arrivals(old[a],old_delay), arrivals(new[a],old_delay))
    assert witness["vote"]
    ref, _, reference = fit(parent, env["old"], train, "S", addr, target)
    assert ref[1] == graph(parent,index,addr,ideal)[1]

    def local_pair(d):
        added = change(arrivals(new[addr],d), arrivals(old[addr],d))
        assert added["vote"]
        return witness["tick"], added["tick"]

    def direction(d):
        expected, actual = local_pair(d)
        return (expected>actual)-(expected<actual), 0

    unstable = []
    def feedback(d):
        v = predict(graph(parent,index,addr,d), new)
        if (first(v,env["theta"]-TOL)>=0) != (first(v,env["theta"]+TOL)>=0):
            unstable.append(d)
        return int(first(v,env["theta"])>=0), 0

    proposals = dict(reference=(ref[1][3],reference), direct=(ideal,[]),
                     difference=grow(0,local_pair), direction=grow(1,direction),
                     reward=grow(2,feedback), frozen=(1,[]))
    records = {}
    for key,(delay,trace) in proposals.items():
        factor = 2 if key in ("difference","direction") else 1
        records[key] = score(env, graph(parent,index,addr,delay), exact=delay is not None,
                             aligned=delay==ideal, submitted=delay is not None,
                             probes=len(trace), attempts=factor*len(trace), trace=trace)
    return dict(theta=env["theta"], parent=parent, delay=ideal, target=index,
                witness=witness, unstable=unstable, records=records)
