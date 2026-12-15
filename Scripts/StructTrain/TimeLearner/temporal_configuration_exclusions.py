"""Conservative exclusions for the common 25 ms comparison, from configuration files.

These are declarations, not evidence that an input was actually simulated.
This index is only one part of the reader's exclusion set. Keep actual edges
even if a translated or rounded copy of the input has different binary ISIs.
"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from .common_temporal_comparison import HZ, Packet, digest, packet, require


def vectors(obj):
    if type(obj) is dict:
        for value in obj.values():
            yield from vectors(value)
    elif type(obj) is list:
        if len(obj) == 4 and all(type(t) in (float, int) for t in obj):
            if all(0 < t < .08 for t in obj) and abs(sum(obj[1:])-.025) < .00015:
                yield "isi", tuple(map(float, obj))
            if (all(type(t) is int for t in obj) and obj[-1]-obj[0] == 500
                    and all(a < b for a, b in zip(obj, obj[1:])) and obj[0] >= 0):
                yield "ticks", tuple(obj)
        else:
            for value in obj:
                if isinstance(value, (list, dict)):
                    yield from vectors(value)


def extract(path):
    raw = path.read_bytes()
    return sha256(raw).hexdigest(), sorted(set(vectors(json.loads(raw))))


def make_index(config_root, workers=4):
    base = Path(config_root)
    manifests = {}
    output = set()
    for family in ("AxoneTimeLearner", "DendrTimeLearner2"):
        files = sorted((base/family).rglob("*.json"))
        require(files, "configuration directory missing")
        roster = {}
        timings, intervals = set(), set()
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for path, (checksum, rows) in zip(files, pool.map(extract, files, chunksize=16)):
                roster[path.relative_to(base).as_posix()] = checksum
                for kind, values in rows:
                    (timings if kind == "ticks" else intervals).add(values)
        physical = {t for t in timings if t[0] > 0}
        relative = {tuple(x-t[0] for x in t): t for t in sorted(physical)}
        require(physical and intervals and all(t in relative for t in timings if not t[0]),
                "relative vector without absolute declaration")
        output.update(packet(t) for t in physical)
        for isi in intervals:
            # Rounded relative timing is a lookup key only. Keep every absolute
            # timing separately and also exclude each exact binary source tuple.
            key = tuple(round(HZ*sum(isi[1:i+1])) for i in range(4))
            require(key in relative, "unresolved binary source")
            output.add(Packet(relative[key], isi))
        manifests[family] = dict(files=len(files), files_sha256=digest(roster),
                                 physical=len(physical), relative=len(relative), binary=len(intervals))
    ordered = sorted(output, key=lambda x: (x.ticks, x.isi))
    keys = [x.identities(historical=True) for x in ordered]
    return dict(schema="common-25ms-exclusions-v1", scope="configuration_only",
                sources=manifests, vectors=keys, sha256=digest([manifests, keys]))


def read_index(index, checksum):
    import struct
    require(index["schema"] == "common-25ms-exclusions-v1" and
            index["scope"] == "configuration_only" and index["sha256"] == checksum and
            digest([index["sources"], index["vectors"]]) == checksum, "exclusion checksum")
    result = []
    for raw, ticks, relative in index["vectors"]:
        p = Packet(tuple(ticks), struct.unpack(">4d", bytes.fromhex(raw)))
        require(p.identities(historical=True) == (raw, tuple(ticks), tuple(relative)),
                "exclusion encoding")
        result.append(p)
    require(result and len(result) == len(set(result)), "empty or duplicate exclusion")
    return tuple(result)
