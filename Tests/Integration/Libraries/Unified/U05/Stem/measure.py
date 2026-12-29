"""Verify tickwise OR of U05.05 native outputs on user-X99 after audit.py."""
import json
import sys
from pathlib import Path

from audit import EDGES, GAINS, HEADER, IDS, N, PANELS, PREFIX, RULES, centers, require
import numpy as np


FIELDS = ("response", "silent", "first_timely", "timely", "strict", "early", "late",
          "repeat", "truncated", "count")
BITS = {b"0": 0, b"1": 1}


def read_outputs(path, labels, admitted):
    """Re-read only the label, tick and binary output. Values 255 indicate absent ticks."""
    outputs = {(prefix+name).encode("ascii"): bytearray([255])*N
               for prefix, ok in zip(PREFIX, admitted) if ok for name in labels}
    with path.open("rb") as stream:
        header = stream.readline().decode("utf-8-sig").rstrip("\r\n").split("\t")
        require(header == HEADER, f"{path} header")
        for line in stream:
            if not line.startswith((b"f_", b"k_")):
                continue
            name, tick, tail = line.split(b"\t", 2)
            t = int(tick)
            wave = outputs.get(name)
            if wave is None or not 0 <= t < N or wave[t] != 255:
                raise ValueError(f"{path} unexpected or repeated sample {name} {t}")
            wave[t] = BITS[tail.rsplit(b"\t", 1)[-1].rstrip(b"\r\n")]
    for name, wave in outputs.items():
        require(255 not in wave, f"{path} incomplete output {name}")
    return {n.decode("ascii"): np.frombuffer(v, dtype=np.uint8) for n, v in outputs.items()}


def spikes(wave, delta=0):
    fronts = np.flatnonzero(np.diff(wave.astype(np.int8), prepend=0) == 1).tolist()
    lo, hi = 520+delta, 1020+delta
    early = sum(t < lo for t in fronts)
    late = sum(t > hi for t in fronts)
    inside = len(fronts)-early-late
    return dict(fronts=fronts, count=len(fronts), response=int(bool(fronts)), silent=int(not fronts),
                timely=int(inside > 0), first_timely=int(bool(fronts) and lo <= fronts[0] <= hi),
                strict=int(inside == 1 and len(fronts) == 1 and not wave[-1]),
                repeat=max(0, len(fronts)-1), early=early, late=late, truncated=int(wave[-1]))


def totals(rows):
    return dict(evaluated=len(rows),
                **{k: sum(row[k] for row in rows) if rows else None for k in FIELDS})


def common_records(start):
    targets = centers(start)
    pos = {f"refP{i}": xy for i, xy in targets.items()}
    neg = {f"refN{i}": (y, x) for i, (x, y) in targets.items()}
    corners = {f"corner{i}_{sx}{sy}": (x+dx, y+dy)
               for i, (x, y) in targets.items()
               for dx, sx in ((-20, "m"), (20, "p"))
               for dy, sy in ((-20, "m"), (20, "p"))}
    edges = {f"edge{k}": pair for k, pair in enumerate(EDGES, 1)}
    points = {**pos, **neg, **corners, **edges}
    require(len(points) == len(set(points.values())) == 28, "common record coverage")
    distances = {n: min(max(abs(a-x), abs(b-y)) for x, y in targets.values())
                 for n, (a, b) in points.items()}
    labels = dict(positive=list(pos), negative=list(neg), corners=list(corners), edges=list(edges))
    return labels, distances


def measure(root, models, scheme, panel, start):
    fields, distances = common_records(start)
    names = list(distances)
    merged = [{n: np.zeros(N, dtype=np.uint8) for n in names} for _ in RULES]
    direct = [dict() for _ in RULES]
    for i in range(start, start+4):
        key = f"{scheme}{i:02d}"
        model = models[key]
        shift = f"shiftP{i}"
        labels = names+[shift]
        require(model["panel"] == panel and set(labels) == set(model["first"]), f"{key} labels")
        waves = read_outputs(root/key/"trace.tsv", labels, model["admitted"])
        for k, prefix in enumerate(PREFIX):
            if not model["admitted"][k]:
                require(all(model["fronts"][name][k] is None for name in labels), f"{key} refusal")
                continue
            events = direct[k][i] = {}
            for name in labels:
                wave = waves[prefix+name]
                event = events[name] = spikes(wave, 37 if name == shift else 0)
                fronts = event["fronts"]
                first = fronts[0] if fronts else None
                require(fronts == model["fronts"][name][k] and first == model["first"][name][k],
                        f"{key} {prefix}{name} audit mismatch")
                if name != shift:
                    merged[k][name] |= wave
            counts = totals(list(events.values()))
            for field, value in model["counts"][RULES[k]].items():
                require(counts[field] == value, f"{key} {prefix} {field} count mismatch")
    results = []
    for k, rule in enumerate(RULES):
        members = direct[k]
        combined = {}
        if members:
            for name in names:
                event = combined[name] = spikes(merged[k][name])
                starts = [row[name]["fronts"][0] for row in members.values() if row[name]["fronts"]]
                require(event["fronts"][:1] == ([min(starts)] if starts else []),
                        f"{panel} {scheme} {rule} {name} first OR mismatch")
                event["distance"] = distances[name]
                event["responders"] = len(starts)
                event["individual_fronts"] = sum(row[name]["count"] for row in members.values())
        # A global shift was presented only to the owner, so it has no group OR.
        summary = dict(rule=rule, admitted=len(members), refused=4-len(members), combined=combined,
                       combined_all=totals(list(combined.values())),
                       all_trials=totals([r for events in members.values() for r in events.values()]),
                       own=totals([r[f"refP{i}"] for i, r in members.items()]),
                       shift=totals([r[f"shiftP{i}"] for i, r in members.items()]),
                       own_corners=totals([r[n] for i, r in members.items()
                                           for n in fields["corners"] if n.startswith(f"corner{i}_")]))
        for field, trials in fields.items():
            summary["combined_"+field] = totals([combined[n] for n in trials if members])
        for field, mask in (("near", lambda d: d <= 20), ("free", lambda d: 20 < d < 60),
                            ("far", lambda d: d >= 60)):
            summary["combined_"+field] = totals([v for v in combined.values() if mask(v["distance"])])
        require(summary["combined_all"]["evaluated"] == (28 if members else 0), "OR coverage")
        results.append(summary)
    return results


def main(root):
    audit = json.loads((root/"audit.json").read_text(encoding="utf-8"))
    require(audit["ok"] and not audit["partial"] and set(audit["models"]) == set(IDS),
            "full audit required")
    out = dict(groups={}, first_checked=0, combined_checked=0)
    print("scheme panel rule admitted ORcenters_firstIn ORcorners_firstIn ORswaps_any "
          "ORedges_any ORfar_any ORfar_N ORearly ORlate ORrepeat ORtruncated ownShift_firstIn")
    for scheme in GAINS:
        panels = out["groups"][scheme] = {}
        for p, panel in enumerate(PANELS):
            rules = panels[panel] = measure(root, audit["models"], scheme, panel, 4*p+1)
            for row in rules:
                merged = row["combined_all"]
                out["first_checked"] += row["all_trials"]["evaluated"]
                out["combined_checked"] += merged["evaluated"]
                print(scheme, panel, row["rule"], row["admitted"],
                      row["combined_positive"]["first_timely"], row["combined_corners"]["first_timely"],
                      row["combined_negative"]["response"], row["combined_edges"]["response"],
                      row["combined_far"]["response"], row["combined_far"]["evaluated"],
                      merged["early"], merged["late"], merged["repeat"], merged["truncated"],
                      row["shift"]["first_timely"], flush=True)
    require(out["first_checked"] == audit["first_checked"], "native response count")
    out["ok"] = True
    with (root/"summary.json").open("x", encoding="utf-8") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
