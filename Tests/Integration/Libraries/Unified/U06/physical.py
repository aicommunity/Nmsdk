"""First-event replay. All contacts receive the full stream at their address."""
from ctypes import CDLL, c_int, c_double, c_void_p
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.signal import lfilter
from equations import soma_response, TICKS, ALPHA, RM, RS
from growth import grow
from samples import encode

policy = CDLL(str(Path(__file__).with_name("controller.so").resolve()))
for name, ret, args in (
    ("propose", c_void_p, [c_int]*5), ("release", None, [c_void_p]),
    ("delay", c_int, [c_void_p]), ("probe", c_int, [c_void_p, c_int, c_int]),
    ("decision", c_int, [c_void_p, c_double, c_double]),
    ("midpoint", c_double, [c_double, c_double]),
    ("prune", c_int, [c_double, c_double, c_int, c_int, c_int])):
    fn = getattr(policy, name)
    fn.restype, fn.argtypes = ret, args

TOL = 1e-10
NO = ("N", 0, 0, 0, 0)


def initial(old):
    lines = encode(old, old)
    paths, steps, reasons = grow("A", lines)
    assert all(r in ("aligned", "fixed") for r in reasons)
    return (paths, NO), steps


def site(graph, old, target=1):
    a, t = old[target]
    return next(i for i, p in enumerate(graph[0]) if p[:2] == (a, old[-1][1]-t))


def edit(graph, old, kind, addr, delay, prefix=0, target=1, offset=0):
    paths, opcode = graph
    assert opcode == NO
    if kind == "D":
        lag = old[-1][1]-old[target][1]+offset
        assert 0 < lag <= 572 and delay <= 641
        child = sorted(paths+[(addr, lag, 1, 1, delay)], key=lambda p: (p[0], -p[1]))
        return child, NO
    if kind == "X":
        assert prefix and all(p[4] > prefix for p in paths if p[0] == addr)
    return paths, (kind, site(graph, old, target), addr, delay, prefix)


def size(graph):
    paths, (kind, index, addr, delay, prefix) = graph
    # Soma compartments, dendritic segments, synapses, axonal units.
    n = len(paths)
    return (n, n+int(kind == "B"), n+int(kind != "N"),
            sum(p[4] for p in paths)+delay-prefix*sum(p[0] == addr for p in paths))


def pulses(ts, delay):
    data = bytearray(TICKS)
    for t in ts:
        assert t+delay+20 < TICKS
        data[t+delay:t+delay+20] = bytes([1])*20
    return bytes(data)


@lru_cache(maxsize=256)
def single(ts, delay):
    origin = soma_response(pulses(ts, 0), 1, 1)
    result = np.zeros(TICKS)
    result[delay:] = origin[:TICKS-delay]
    return result


@lru_cache(maxsize=256)
def shared(ts, delay, us, other):
    if not us:
        return single(ts, delay)
    if not ts:
        return single(us, other)
    # Two distinct conductances add before integration, even if the two
    # pulse trains overlap in time. No averaging of synapses.
    s = np.frombuffer(pulses(ts, delay), dtype=np.uint8)+np.frombuffer(pulses(us, other), dtype=np.uint8)
    z = lfilter([.05], [1., -.95], s)*(RM/RS)
    x = 0.
    wave = np.empty(TICKS)
    for i, value in enumerate(z.tolist()):
        x += ALPHA*(1.+value)*(value-(1.+value)*x)
        wave[i] = x
    return lfilter([ALPHA], [1., ALPHA-1.], wave)


def predict(graph, data):
    paths, (kind, index, addr, delay, prefix) = graph
    v = np.zeros(TICKS)
    for j, (a, lag, length, contacts, d) in enumerate(paths):
        assert length == contacts == 1
        ts = tuple(data[a])
        if j != index or kind == "N":
            y = single(ts, d)
        elif kind == "B":
            y = .5*(single(ts, d)+single(tuple(data[addr]), delay))
        else:
            assert kind in ("S", "X")
            y = shared(ts, d, tuple(data[addr]), delay)
        v += y
    v /= len(paths)
    assert np.isfinite(v).all() and v.max() < 1.
    return v


def first(v, theta):
    passed = v >= theta
    return int(passed.argmax()) if passed.any() else -1


def last(data):
    return max(t for ts in data.values() for t in ts)


def bounds(graph, train):
    lo, hi = 0., 1.
    samples = {}
    for key, (data, pos) in train.items():
        v = predict(graph, data)
        if pos:
            t = last(data)
            inside = float(v[t:t+501].max())
            outside = float(max(v[:t].max(), v[t+501:].max()))
            samples[key] = (inside, outside)
            lo, hi = max(lo, outside), min(hi, inside)
        else:
            samples[key] = (0., float(v.max()))
            lo = max(lo, samples[key][1])
    theta = policy.midpoint(lo, hi)
    assert theta >= 0.
    return dict(lo=lo, hi=hi, theta=theta, peaks=samples)


def measure(graph, test, theta):
    assert theta > 0
    ticks, errors, uncertain = {}, [], []
    for key, (data, positive) in test.items():
        v = predict(graph, data)
        t = ticks[key] = first(v, theta)
        if first(v, theta-TOL) != first(v, theta+TOL):
            uncertain.append(key)
        if (positive and not last(data) <= t <= last(data)+500) or (not positive and t >= 0):
            errors.append(key)
    return dict(ticks=ticks, errors=errors, sensitive=uncertain)


def fit(graph, old, train, kind, addr, target=1):
    # The identity of a possible incoming edge is inferred from the newly
    # demonstrated event. A global clock and the old path map are available.
    prefix = 16 if kind == "X" else 0
    slot = -1 if kind == "D" else site(graph, old, target)
    lag = old[-1][1]-old[target][1]
    proposal = policy.propose("DSBX".index(kind), addr, slot, prefix, lag)
    assert proposal
    try:
        log = []
        reference = int(single((20,), 1).argmax())
        while True:
            d = policy.delay(proposal)
            tick = int(single((20,), d).argmax())
            log.append((d, tick, reference))
            status = policy.probe(proposal, tick, reference)
            assert status in (0, 1) and len(log) <= 20, "failed to align"
            if status:
                break
        candidate = edit(graph, old, kind, addr, d, prefix, target)
        cal = bounds(candidate, train)
        accepted = policy.decision(proposal, cal["lo"], cal["hi"])
        assert accepted == int(cal["theta"] > 0)
        return candidate, cal, log
    finally:
        policy.release(proposal)
