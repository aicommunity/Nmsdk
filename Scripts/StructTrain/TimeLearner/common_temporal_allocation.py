"""Reader-side deterministic allocation of one fresh, matched 25 ms problem.

Store seed and design off the simulation workers. Reveal train and calibration
inputs separately. The held-out panel is presented without slot or role labels.
"""
from hashlib import sha256
import json
from pathlib import Path

from .common_temporal_comparison import Design, VERSION, WIDTH, digest, packet, require


class Draw:
    def __init__(self, seed):
        require(type(seed) is bytes and len(seed) == 32, "allocation seed")
        self.seed = seed
        self.count = 0

    def choose(self, n):
        # Rejection avoids bias when the domain size does not divide 2**64.
        limit = (2**64 // n)*n
        while self.count < 20000:
            self.count += 1
            raw = sha256(VERSION.encode("ascii")+self.seed+self.count.to_bytes(4, "big")).digest()
            x = int.from_bytes(raw[:8], "big")
            if x < limit:
                return x % n
        raise ValueError("finite allocation budget")


def training_controls(ticks):
    """The seven non-target rows of PacketStability.h, in training order."""
    _, x, y, _ = ticks
    pairs = [(x-1, y), (x, y+1), (x+1, y), (x, y-1), (x-1, y-1), (60, max(100, 560-y)), (x+1, y+1)]
    return [packet((20, a, b, 520)) for a, b in pairs]


def early_probes(ticks):
    """Cover every possible probe of earlyMaximum, including step+1."""
    y = max(100, 560-ticks[2])
    return [packet((20, 60, k, 520)) for k in range(max(100, y-9), min(480, y+9)+1)]


def allocate(seed, excluded, *, distant_from=(), reserve_controls=False, reserve_early=False):
    """Exclude the closed WIDTH-neighbourhood of each listed historical target.

    Only the target is subject to this additional constraint. Keep the original
    draw sequence for declarations made before the distance rule.
    """
    centers = [packet(tuple(ticks)) for ticks in distant_from]
    for center in centers:
        center.identities()
        require(center.ticks[0] == 20, "target reference origin")
    excluded = tuple(excluded)
    require(excluded, "history required")
    draw = Draw(seed)
    used = [set(), set(), set()]
    for row in excluded:
        for index, key in zip(used, row.identities(historical=True)):
            index.add(key)

    def fresh(target=None, close=None):
        while True:
            if close:
                a, b = [k+draw.choose(2*WIDTH+1)-WIDTH for k in target.ticks[1:3]]
            else:
                a, b = 60+draw.choose(421), 60+draw.choose(421)
            if a < 60 or b-a < 40 or b > 480:
                continue
            if close is False and max(abs(a-target.ticks[1]), abs(b-target.ticks[2])) <= WIDTH:
                continue
            if target is None and any(max(abs(a-p.ticks[1]), abs(b-p.ticks[2])) <= WIDTH
                                      for p in centers):
                continue
            if target is None and reserve_controls:
                # Geometric support only. No model evaluation during the draw.
                if a == 60 or b == 480 or b-a == 40:
                    continue
                if len(set(training_controls((20, a, b, 520)))) != 7:
                    continue
            row = packet((20, a, b, 520))
            keys = row.identities()
            if any(k in s for s, k in zip(used, keys)):
                continue
            for index, key in zip(used, keys):
                index.add(key)
            return row

    target = fresh()
    if reserve_controls:
        for p in training_controls(target.ticks):
            for s, k in zip(used, p.identities()):
                s.add(k)

    if reserve_early:
        for p in early_probes(target.ticks):
            for s, k in zip(used, p.identities()):
                s.add(k)

    def panel(n, calibration):
        rows = [fresh(target, i < n//2) for i in range(n)]
        if not calibration:
            rows.append(target)
        for i in range(len(rows)-1, 0, -1):
            j = draw.choose(i+1)
            rows[j], rows[i] = rows[i], rows[j]
        return tuple(([target] if calibration else [])+rows)

    design = Design(target, panel(16, True), panel(32, False))
    return design, design.verify(excluded), draw.count


def stimulus(row):
    return dict(isi_s=list(row.isi), expected_source_ticks=list(row.ticks))


def seal(directory, seed, excluded, declaration):
    """Exclusive reader-side writing. Partial output never has a release marker."""
    root = Path(directory)
    excluded = tuple(excluded)
    design, fingerprint, draws = allocate(seed, excluded,
                                          distant_from=declaration.get("distant_from", ()),
                                          reserve_controls=declaration.get("reserve_controls", False),
                                          reserve_early=declaration.get("reserve_early", False))
    root.mkdir(mode=0o700)
    def write(name, raw):
        p = root/name
        with p.open("xb") as f:
            f.write(raw)
        p.chmod(0o400)
        require(p.read_bytes() == raw, "sealed content changed")
        return sha256(raw).hexdigest()

    def encode(value):
        return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()

    write("allocation.json", encode(dict(protocol=VERSION, seed=seed.hex(), draws=draws,
          excluded=[x.identities(historical=True) for x in excluded], declaration=declaration)))
    test = encode([stimulus(row) for row in design.test])
    first = write("axon.closed", test)
    require(first == write("dendrite.closed", test), "twin mismatch")
    info = dict(protocol=VERSION, design=fingerprint, declaration=digest(declaration),
                train=write("train.json", encode(stimulus(design.target))),
                calibration=write("calibration.json", encode([stimulus(p) for p in design.calibration])),
                sealed=first)
    write("commitment.json", encode(info))
    return info


def verify_seal(directory, commitment):
    """Reconstruct only on the independent reader. Do not log the return value."""
    import struct
    from .common_temporal_comparison import Packet
    root = Path(directory)
    require(json.loads((root/"commitment.json").read_bytes()) == commitment, "commitment mismatch")
    allocation = json.loads((root/"allocation.json").read_bytes())
    require(allocation["protocol"] == commitment["protocol"] == VERSION and
            digest(allocation["declaration"]) == commitment["declaration"], "declaration mismatch")
    previous = []
    for raw, ticks, rel in allocation["excluded"]:
        p = Packet(tuple(ticks), struct.unpack(">4d", bytes.fromhex(raw)))
        require(p.identities(historical=True) == (raw, tuple(ticks), tuple(rel)), "history encoding")
        previous.append(p)
    d, uid, count = allocate(bytes.fromhex(allocation["seed"]), previous,
                             distant_from=allocation["declaration"].get("distant_from", ()),
                             reserve_controls=allocation["declaration"].get("reserve_controls", False),
                             reserve_early=allocation["declaration"].get("reserve_early", False))
    require(count == allocation["draws"] and uid == commitment["design"], "allocation mismatch")
    for name, key, expected in [
            ("train.json", "train", stimulus(d.target)),
            ("calibration.json", "calibration", list(map(stimulus, d.calibration))),
            ("axon.closed", "sealed", list(map(stimulus, d.test))),
            ("dendrite.closed", "sealed", list(map(stimulus, d.test)))]:
        raw = (root/name).read_bytes()
        require(sha256(raw).hexdigest() == commitment[key] and json.loads(raw) == expected,
                "sealed packet mismatch")
    return d, tuple(previous)
