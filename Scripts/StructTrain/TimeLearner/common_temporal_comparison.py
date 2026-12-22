"""Common 25 ms comparison. Only the independent reader sees the full design.

Adapters pass measured source and receiver samples from verified native windows.
A declaration alone cannot prove that the simulator ran or that a run was cold.
Do not pass labels, the design, the exclusion list, or the seed to the model.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import struct

HZ, WIDTH, END = 20000, 20, 30000
# The 20-tick exclusion in the original comparison is an archival convention.
# The current 10/30-tick decision rule lives in limits.protocol.
LEGACY_NEAR_RADIUS = 20
VERSION = "common-25ms-four-pulses-v1"
ROLES = ("calibration", "test")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return sha256(json.dumps(value, separators=(",", ":"), sort_keys=True,
                             allow_nan=False).encode("ascii")).hexdigest()


def valid_id(value):
    return (type(value) is str and len(value) == 64 and
            all(ch in "0123456789abcdef" for ch in value))


@dataclass(frozen=True)
class Packet:
    ticks: tuple
    isi: tuple

    def identities(self, *, historical=False):
        require(type(self.ticks) is tuple and len(self.ticks) == 4 and
                all(type(t) is int and 0 < t <= END-WIDTH for t in self.ticks)
                and all(b-a >= (1 if historical else 40) for a, b in zip(self.ticks, self.ticks[1:]))
                and self.ticks[-1]-self.ticks[0] == 500, "input grid")
        require(type(self.isi) is tuple and len(self.isi) == 4 and
                all(type(x) is float and math.isfinite(x) and x > 0 for x in self.isi),
                "input intervals")
        return (struct.pack(">4d", *self.isi).hex(), self.ticks,
                tuple(t-self.ticks[0] for t in self.ticks))


def packet(ticks):
    # The adapter must independently verify the realized edges after generation.
    return Packet(ticks, tuple((b-a)/HZ for a, b in zip((0,)+ticks, ticks)))


def near_target(p, target):
    return max(abs(x-y) for x, y in zip(p.ticks, target.ticks)) <= LEGACY_NEAR_RADIUS


def physical_events(row, expected, threshold):
    """Verify every sample, including the tail. No labels or expected decisions here."""
    from .limits.protocol import validate_times
    ticks = validate_times(expected, WIDTH+1)
    require(len(ticks) <= 256 and ticks[-1] <= END-WIDTH, 'event range')
    require(row.isi == tuple((b-a)/HZ for a,b in zip((0,)+ticks,ticks)), 'physical intervals')
    require(type(threshold) is float and 0 < threshold < 1 and row.threshold == threshold,
            'physical threshold')
    require(all(len(s) == END+1 for s in (row.time, row.source, row.output, row.potential)),
            'incomplete physical window')
    high = {t+i for t in ticks for i in range(WIDTH)}
    spikes = []
    for k in range(END+1):
        require(abs(row.time[k]-k/HZ) <= 2e-12, 'physical clock')
        require(row.source[k] == int(k in high), 'physical waveform')
        require(row.output[k] in (0., 1.) and math.isfinite(row.potential[k]), 'physical receiver')
        if row.output[k] and (not k or not row.output[k-1]):
            spikes.append(k)
    return spikes


def negative_counts(items):
    complete = [item for item in items if "missing" not in item]
    return dict(planned=len(items), observed=len(complete),
                false_positives=sum(bool(item["spikes"]) for item in complete))


@dataclass(frozen=True)
class Design:
    target: Packet
    calibration: tuple
    test: tuple

    def panel(self, role):
        require(role in ROLES, "role")
        return getattr(self, role)

    def verify(self, excluded):
        """Check the entire split on the reader host, retaining target repeats."""
        banned = [set(), set(), set()]
        for p in excluded:
            for s, k in zip(banned, p.identities(historical=True)):
                s.add(k)
        require(all(banned), "historical exclusion set")
        history = digest([sorted(s) for s in banned])
        self.target.identities()
        origin = self.target.ticks[0]
        for role, size in zip(ROLES, (17, 33)):
            panel = self.panel(role)
            require(type(panel) is tuple and len(panel) == size and
                    panel.count(self.target) == 1, "panel roster")
            near = 0
            for p in panel:
                p.identities()
                require(p == packet(p.ticks) and p.ticks[0] == origin, "input encoding")
                if p != self.target:
                    # Half of each negative panel moves the two inner edges by
                    # at most 1 ms. The remainder is outside this neighbourhood.
                    near += near_target(p, self.target)
            require(near*2 == size-1, "negative strata")
        for p in (self.target, *(p for role in ROLES for p in self.panel(role)
                                 if p != self.target)):
            for s, k in zip(banned, p.identities()):
                require(k not in s, "reused input")
                s.add(k)
        return digest([VERSION, history, [[p.identities() for p in self.panel(r)] for r in ROLES]])


@dataclass(frozen=True)
class Trace:
    """One native recording, associated by the adapter with a run and a slot."""
    slot: int
    run: str
    recording: str
    graph: str
    threshold: float
    isi: tuple
    time: tuple
    source: tuple
    output: tuple
    potential: tuple


def measure(row, expected, graph, threshold):
    require(valid_id(graph) and row.graph == graph and valid_id(row.run) and valid_id(row.recording), "model or run")
    require(type(threshold) is float and type(row.threshold) is float and
            math.isfinite(threshold) and threshold > 0 and row.threshold == threshold,
            "threshold")
    require(row.isi == expected.isi and Packet(expected.ticks, row.isi).identities()
            == expected.identities(), "intervals")
    require(all(len(s) == END+1 for s in (row.time, row.source, row.output, row.potential)),
            "incomplete window")
    pulses = {t+i for t in expected.ticks for i in range(WIDTH)}
    spikes = []
    for k in range(END+1):
        require(math.isfinite(row.time[k]) and
                abs((row.time[k]-row.time[0])-k/HZ) <= 2e-12, "sample grid")
        require(row.source[k] == int(k in pulses), "realized input")
        require(row.output[k] in (0., 1.) and math.isfinite(row.potential[k]), "receiver")
        if row.output[k] and (k == 0 or not row.output[k-1]):
            spikes.append(k)
    boundary = expected.ticks[-1]
    return dict(spikes=spikes, early=sum(t < boundary for t in spikes),
                late=sum(t >= boundary for t in spikes), repeat=len(spikes) > 1,
                before=max(row.potential[:boundary]), after=max(row.potential[boundary:]),
                waveform=sha256(struct.pack(">"+str(END+1)+"d", *row.output)).hexdigest())


def read_panel(panel, rows, graph, threshold, *, missing=()):
    """Missing windows are explicit and carry no classification."""
    found = {}
    for row in rows:
        k = row.slot
        require(type(k) is int and 0 <= k < len(panel) and k not in found, "slot")
        found[k] = measure(row, panel[k], graph, threshold)
    for k, why in missing:
        require(type(k) is int and 0 <= k < len(panel) and k not in found and
                type(why) is str and why.strip(), "missing reason")
        found[k] = dict(missing=why)
    require(len(found) == len(panel), "unaccounted window")
    return [found[i] for i in range(len(panel))]


def calibrate(design, fingerprint, excluded, trained, fitted, reference, candidate, confirmation,
              *, reference_threshold=1., training_floor=None):
    require(design.verify(excluded) == fingerprint, "declaration")
    panel = design.calibration
    target = panel.index(design.target)
    reference, candidate, confirmation = map(list, (reference, candidate, confirmation))
    sources = [x.recording for group in (reference, candidate, confirmation) for x in group]
    require(len(sources) == len(set(sources)), "calibration window reused")
    require(type(reference_threshold) is float and 0 < reference_threshold <= 1., "reference threshold")
    observations = read_panel(panel, reference, trained, reference_threshold)
    require(all(not x["spikes"] for x in observations), "active characterization")
    hi = observations[target]["after"]
    lo = max([observations[target]["before"]] +
             [max(x["before"], x["after"]) for i, x in enumerate(observations) if i != target])
    if training_floor is not None:
        require(type(training_floor) is float and 0 <= training_floor < hi, "training floor")
        lo = max(lo, training_floor)
    th = (lo+hi)/2
    require(0 < th and lo < th < hi and trained != fitted, "no verified gap")
    first = read_panel(panel, candidate, fitted, th)
    second = read_panel(panel, confirmation, fitted, th)
    require(first == second, "calibration changed")
    for slot, x in enumerate(first):
        require(x["early"] == 0 and x["late"] == int(slot == target), "calibration error")
    return dict(protocol=fingerprint, trained=trained, graph=fitted, threshold=th,
                lower=lo, upper=hi, calibration=digest([observations, first, second]), recordings=sources)


def evaluate(design, fingerprint, excluded, admission, admission_sha, rows, cold, *, missing=()):
    require(design.verify(excluded) == fingerprint == admission["protocol"] and
            digest(admission) == admission_sha, "frozen calibration")
    graph, th = admission["graph"], admission["threshold"]
    panel = design.test
    rows = list(rows)
    sources = [x.recording for x in rows] + ([cold.recording] if cold is not None else [])
    require(len(sources) == len(set(sources)) and
            not set(sources).intersection(admission["recordings"]), "test window reused")
    observed = read_panel(panel, rows, graph, th, missing=missing)
    target = panel.index(design.target)
    foils = [x for i, x in enumerate(observed) if i != target and "missing" not in x]
    repeat = None
    if cold is not None:
        require(type(cold.slot) is int and cold.slot == target and
                all(row.run != cold.run for row in rows), "cold process")
        copy = measure(cold, design.target, graph, th)
        if "missing" not in observed[target]:
            repeat = copy == observed[target]
    groups = {"near": [], "other": []}
    for i, p in enumerate(panel):
        if i != target:
            groups["near" if near_target(p, design.target) else "other"].append(observed[i])
    return dict(protocol=fingerprint, admission=admission_sha, graph=graph,
                target=observed[target], observed=observed, cold_equal=repeat,
                by_group={name: negative_counts(items) for name, items in groups.items()},
                negatives=len(foils), false_positives=sum(bool(x["spikes"]) for x in foils),
                complete=len(foils) == 32 and "missing" not in observed[target] and repeat is True)


def compare(design, excluded, dendrite, axon):
    """Only call after independent evaluation of both frozen admissions."""
    fingerprint = design.verify(excluded)
    require(dendrite["admission"] != axon["admission"] and
            dendrite["graph"] != axon["graph"], "same classifier")
    for result in (dendrite, axon):
        require(result["protocol"] == fingerprint and result["complete"] is True and
                len(result["observed"]) == len(design.test), "incomplete comparison")
    counts = {k: 0 for k in ("both", "dendrite", "axon", "neither")}
    per_slot = []
    for i, p in enumerate(design.test):
        a, b = [result["observed"][i]["spikes"] for result in (dendrite, axon)]
        target = p == design.target
        if not target:
            counts["both" if a and b else "dendrite" if a else "axon" if b else "neither"] += 1
        per_slot.append(dict(slot=i, target=target, dendrite=a, axon=b,
                             packet=digest(p.identities())))
    return dict(protocol=fingerprint, negative_responses=counts, pairs=per_slot)
