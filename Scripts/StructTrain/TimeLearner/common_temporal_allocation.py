"""Reader-side deterministic allocation of one fresh, matched 25 ms problem.

Store seed and design off the simulation workers. Reveal train and calibration
inputs separately. The held-out panel is presented without slot or role labels.
"""
from hashlib import sha256
import json
from pathlib import Path

from .common_temporal_comparison import Design, VERSION, LEGACY_NEAR_RADIUS, digest, packet, require


def labelled_controls(target, rule):
    """Independent enumeration for PacketLimits.h. Report inaccessible controls."""
    from .limits.protocol import EXACT, TOLERANT, classify, fixed
    target = fixed(target)
    if rule not in (EXACT, TOLERANT):
        raise ValueError('unknown rule')
    planned, skipped = [(target, classify(target, target, rule)[1])], []
    for radius in ((1,) if rule == EXACT else (10,30)):
        for i in range(9):
            if i == 4:
                continue
            x = target[1]+(i//3-1)*radius
            y = target[2]+(i%3-1)*radius
            t = (20,x,y,520)
            if x < 60 or y > 480 or y-x < 40:
                skipped.append((t,'interval'))
            else:
                planned.append((t,classify(target,t,rule)[1]))
    return planned, skipped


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


def middle_controls(ticks):
    """Geometric superset of protectMiddlePair, independent of the learned topology."""
    _, x, y, _ = ticks
    if x-20 >= y-x or y-20-x <= 20 or y+20 > 480:
        return []
    return [packet((20, y-20, y+20, 520))]


def contrast_group(target, row):
    dx, dy = [v-u for u, v in zip(target.ticks[1:3], row.ticks[1:3])]
    if not dx and not dy:
        return "target"
    if max(abs(dx), abs(dy)) > LEGACY_NEAR_RADIUS:
        return "other"
    return "both" if dx and dy else "second" if dx else "third"


def check_contrasts(design):
    """C13. Count one-coordinate controls separately, before inspecting outputs."""
    from collections import Counter
    groups = Counter(contrast_group(design.target, row) for row in design.test)
    require(groups == dict(target=1, second=4, third=4, both=8, other=16),
            "contrast distribution")
    _, x, y, _ = design.target.ticks
    shifts = {(p.ticks[1]-x, p.ticks[2]-y) for p in design.test}
    require({(-2,0), (2,0), (0,-2), (0,2), (1,-1), (-1,1)} <= shifts,
            "missing close contrasts")
    avoid = training_controls(design.target.ticks) + early_probes(design.target.ticks)
    require(set(avoid).isdisjoint(design.test + design.calibration), "training overlap")


def allocate(seed, excluded, *, distant_from=(), reserve_controls=False, reserve_early=False,
             contrasts=False, reserve_middle=False, require_middle=False, close_pair=False):
    """Exclude the legacy near neighbourhood of each listed historical target.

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

    require(not contrasts or (reserve_controls and reserve_early), "contrast controls")
    require(not require_middle or (contrasts and reserve_middle), "middle pair must be reserved")
    reserved = []

    def unused(row):
        return all(k not in s for s, k in zip(used, row.identities()))

    def select_contrasts(t):
        # Reserve the most informative six inputs before calibration. Choose
        # two further axial offsets from each axis and six joint shifts using
        # the same reader-side seed. Only grid support and history enter here.
        _, x, y, _ = t
        if x < 62 or y > 478 or y-x < 42:
            return []
        avoid = set(training_controls(t) + early_probes(t))
        if reserve_middle:
            extra = middle_controls(t)
            if any(not unused(p) for p in extra):
                return []
            avoid.update(extra)

        def candidate(dx, dy):
            if x+dx < 60 or y+dy > 480 or y+dy-x-dx < 40:
                return None
            p = packet((20, x+dx, y+dy, 520))
            return p if p not in avoid and unused(p) else None

        out = [candidate(i, j) for i, j in
               ((-2,0), (2,0), (0,-2), (0,2), (1,-1), (-1,1))]
        if None in out:
            return []
        for axis in (0, 1):
            options = []
            for h in range(-LEGACY_NEAR_RADIUS, LEGACY_NEAR_RADIUS+1):
                if abs(h) <= 2:
                    continue
                q = candidate(h,0) if axis == 0 else candidate(0,h)
                if q is not None:
                    options.append(q)
            if len(options) < 2:
                return []
            for _ in range(2):
                out.append(options.pop(draw.choose(len(options))))
        while len(out) < 16:
            dx, dy = (draw.choose(2*LEGACY_NEAR_RADIUS+1)-LEGACY_NEAR_RADIUS for _ in range(2))
            if dx and dy:
                q = candidate(dx, dy)
                if q is not None and q not in out:
                    out.append(q)
        return out

    def fresh(target=None, close=None):
        while True:
            if close:
                a, b = [k+draw.choose(2*LEGACY_NEAR_RADIUS+1)-LEGACY_NEAR_RADIUS for k in target.ticks[1:3]]
            else:
                a, b = 60+draw.choose(421), 60+draw.choose(421)
            if a < 60 or b-a < 40 or b > 480:
                continue
            if close is False and max(abs(a-target.ticks[1]), abs(b-target.ticks[2])) <= LEGACY_NEAR_RADIUS:
                continue
            if target is None and any(max(abs(a-p.ticks[1]), abs(b-p.ticks[2])) <= LEGACY_NEAR_RADIUS
                                      for p in centers):
                continue
            if target is None and close_pair and b-a>60:
                continue
            if target is None and reserve_controls:
                # Geometric support only. No model evaluation during the draw.
                if a == 60 or b == 480 or b-a == 40:
                    continue
                if len(set(training_controls((20, a, b, 520)))) != 7:
                    continue
            row = packet((20, a, b, 520))
            if target is None and require_middle and not middle_controls(row.ticks):
                continue
            keys = row.identities()
            if any(k in s for s, k in zip(used, keys)):
                continue
            if target is None and contrasts:
                reserved[:] = select_contrasts(row.ticks)
                if not reserved:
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

    if reserve_middle:
        require(contrasts, "middle control requires contrasts")
        for p in middle_controls(target.ticks):
            for s, k in zip(used, p.identities()):
                s.add(k)

    for row in reserved:
        for s, k in zip(used, row.identities()):
            s.add(k)

    def panel(n, calibration):
        if contrasts and not calibration:
            rows = reserved + [fresh(target, False) for _ in range(n//2)]
        else:
            rows = [fresh(target, i < n//2) for i in range(n)]
        if not calibration:
            rows.append(target)
        for i in range(len(rows)-1, 0, -1):
            j = draw.choose(i+1)
            rows[j], rows[i] = rows[i], rows[j]
        return tuple(([target] if calibration else [])+rows)

    design = Design(target, panel(16, True), panel(32, False))
    if contrasts:
        check_contrasts(design)
    if reserve_middle:
        require(set(middle_controls(target.ticks)).isdisjoint(design.test + design.calibration),
                "middle control overlap")
    return design, design.verify(excluded), draw.count


def stimulus(row):
    return dict(isi_s=list(row.isi), expected_source_ticks=list(row.ticks))


def allocation_options(declaration):
    """Use one rule for allocation and replay. Preserve legacy declarations."""
    name = declaration.get("name", "")
    legacy = name in ("S25-N", "C15", "C16", "C17", "C18", "C19", "C20", "C21")
    contrasts = legacy or name in ("C13", "C14") or bool(declaration.get("contrasts"))
    reserve = legacy or declaration.get("reserve_middle", False)
    if name.startswith("C") and name[1:].isdigit() and int(name[1:])>=22:
        require(contrasts and reserve, "missing contrast or middle control declaration")
    return dict(distant_from=declaration.get("distant_from", ()),
                reserve_controls=declaration.get("reserve_controls", False),
                reserve_early=declaration.get("reserve_early", False),
                contrasts=contrasts, reserve_middle=reserve,
                require_middle=declaration.get("require_middle", False),
                close_pair=declaration.get("close_pair", False))


def seal(directory, seed, excluded, declaration):
    """Exclusive reader-side writing. Partial output never has a release marker."""
    root = Path(directory)
    excluded = tuple(excluded)
    design, fingerprint, draws = allocate(seed, excluded, **allocation_options(declaration))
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
                             **allocation_options(allocation["declaration"]))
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
