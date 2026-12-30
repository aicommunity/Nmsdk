"""U05.16. Verify group counts and effective novelty at the pulse synapses.

From U05-16 on user-X99 after check16.py and maps16.py:
PYTHONPATH=tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools python3 tools/transfer16.py

Primary results always include every assigned condition. Fresh removes
matches to any training input of any of the four neurons or to one of the
five development conditions at the same coordinates. Strict additionally
excludes matches to both earlier test series at the same coordinates.
The 00 far check excludes just the group's actual far probe coordinates.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import shutil

import numpy as np

from maps16 import inputs
from prior_terminal import audit, require
from transfer14 import add, difference, repeated, rises, table
from transfer15 import same_coordinates, verify_lines


ROOT = Path("work/series16")
PANELS = {"P37": (37, (126, 342, 216, 443)), "P53": (53, (148, 350, 237, 425)),
          "P57": (57, (172, 411, 262, 320)), "P61": (61, (205, 418, 305, 155))}
SETS = {"old": ("P37",), "new": ("P53", "P57", "P61")}
GAINS = {"12": 1.2, "16": 1.6}
ARMS = ("R", "JM", "JG", "JN", "JP", "T", "JT", "F", "JF")
BASES = {"R": "R", "T": "T", "F": "F", "JT": "JT", "N": "JN"}
KNOWN = ("00", "10", "01", "20", "02")
EARLIER = ("30", "03", "21", "12")
PREVIOUS = ("40", "04", "31", "13", "22")
PRIMARY = ("50", "05", "41", "14", "32", "23")
HELD = PREVIOUS + PRIMARY
TEST = ("00", *HELD, "back")
CORNERS = {"mm": (-20, -20), "mp": (-20, 20), "pm": (20, -20), "pp": (20, 20)}
FAR_STEPS = ((-60, 0), (60, 0), (0, -60), (0, 60))
SCENARIOS = list(product(ARMS, TEST))
SHAPE = (459, 419)
SILENT = 1600


def signal_masks(lines, code):
    edges = {(j, d): [rises(np.frombuffer(x, dtype=np.uint8)) for x in lines[code, j, d]]
             for j in (0, 1) for d in range(6)}
    same = same_coordinates(edges, HELD, KNOWN)
    previous = same_coordinates(edges, PRIMARY, PREVIOUS + EARLIER)
    return edges, same, previous


def far_examples(u, v, centers):
    """Preserve the original direction indices even when a point is omitted."""
    result = {}
    for i, (du, dv) in enumerate(FAR_STEPS):
        r, c = u+du, v+dv
        if not (0 <= r < SHAPE[0] and 0 <= c < SHAPE[1]):
            continue
        if all(max(abs(r-x), abs(c-y)) >= 60 for x, y in centers):
            result[f"far{i}"] = r, c
    return result


def direct(folder, code, u, v, data, lines, counts, probes):
    names = {"center", "quiet", "lineA", "lineB", *(f"drop{i}" for i in range(1, 7)),
             *(p+c for p, c in product(KNOWN, CORNERS))}
    names.update(probes)
    train = audit.read_traces(folder/"R00/train.tsv", names, header=False)
    for pattern, corner in product(KNOWN, CORNERS):
        verify_lines(train[pattern+corner], lines, code, u, v, pattern, corner, folder.name)
        counts["train_lines"] += 2
    for label, (r, c) in probes.items():
        raw = train[label]
        for j, index in enumerate((r, c)):
            waveform = np.frombuffer(lines[code, j, 0][index], dtype=np.uint8)
            require(np.array_equal(raw[:, 2+j], waveform), (folder.name, label, "far transmission"))
            onsets = ((20, r+41, 520), (60, c+81, 520))[j]
            source = np.zeros(SILENT, dtype=np.uint8)
            for onset in onsets:
                source[onset:onset+20] = 1
            require(np.array_equal(raw[:, j], source), (folder.name, label, "far stimulus"))
            counts["train_lines"] += 1
    counts["far_records"] += len(probes)
    training = {(rises(x[:, 2]), rises(x[:, 3])) for x in train.values()}
    counts["training_records"] += len(train)

    selected = {}
    for arm, design, threshold in table(folder/"arms.tsv", "arm design threshold"):
        require(arm not in selected, folder.name+" duplicate rule")
        selected[arm] = design, float(threshold)
    require(set(selected) == set(ARMS), folder.name+" arms")
    # A branch geometry can have distinct operating thresholds. Even the
    # return trials retain a separate record per original operating pair.
    owners, by_pair = {}, {}
    for a in ARMS:
        design, threshold = selected[a]
        require(design in ("R00", "J01", "J02") and 0. < threshold <= 1., folder.name+" decision")
        owners[a] = by_pair.setdefault((design, threshold), a)
    counts["operating_pairs"] += len(by_pair)
    measured = {a+p+c for a, p, c in product(by_pair.values(), TEST, CORNERS)}
    traces = audit.read_traces(folder/"test.tsv", measured, header=False)
    counts["test_records"] += len(traces)
    seen = set()
    for arm, p, c, t in table(folder/"first.tsv", "arm pattern corner tick"):
        require((arm, p, c) not in seen, folder.name+" duplicate response")
        seen.add((arm, p, c))
        dx, dy = CORNERS[c]
        obs = traces[owners[arm]+p+c]
        first = int(np.flatnonzero(obs[:, 5] > 0).min(initial=SILENT))
        require(first == int(t) == data[SCENARIOS.index((arm, p)), u+dx, v+dy],
                (folder.name, arm, p, c, "first observation"))
        if owners[arm] == arm:
            verify_lines(obs, lines, code, u, v, p, c, folder.name)
            counts["test_lines"] += 2
        counts["direct_matches"] += 1
    require(seen == set(product(ARMS, TEST, CORNERS)), folder.name+" control coverage")
    return training


def pairs(first, arm, pattern, pos, far):
    return {"vs_"+label: difference(first[other, pattern], first[arm, pattern], pos, far)
            for label, other in BASES.items()}


def filtered(row, tag, mask, miss, false, first, arm, p, pos, far):
    nmiss, nfalse = int((miss & mask).sum()), int((false & mask).sum())
    row[tag] = int((pos & mask).sum())
    row[tag+"_missed"] = nmiss
    row[tag+"_far"] = int((far & mask).sum())
    row[tag+"_false"] = nfalse
    for name, diff in pairs(first, arm, p, pos & mask, far & mask).items():
        require(diff["miss_introduced"]+diff["miss_both"] == nmiss and
                diff["false_introduced"]+diff["false_both"] == nfalse, (arm, p, tag, name))
        row[tag+"_"+name] = diff


def count(first, arm, p, pos, far, corners, exclusions, probes):
    t = first[arm, p]
    tp = t[pos]
    row = dict(positive=int(tp.size), misses=int(np.count_nonzero((tp < 520) | (tp > 1020))),
               early=int(np.count_nonzero(tp < 520)), late=int(np.count_nonzero((tp > 1020) & (tp < SILENT))),
               silent=int(np.count_nonzero(tp == SILENT)), far_size=int(far.sum()),
               far=int(np.count_nonzero(t[far] < SILENT)), middle_size=int((~(pos | far)).sum()),
               middle=int(np.count_nonzero(t[~(pos | far)] < SILENT)))
    miss = pos & ((t < 520) | (t > 1020))
    row.update(corners=int((miss & corners).sum()), outside_corners=int((miss & ~corners).sum()))
    row.update(pairs(first, arm, p, pos, far))
    if p == "00":
        untouched = far & ~probes
        row.update(far_probes=int(probes.sum()), far_probe_false=int((probes & (t < SILENT)).sum()),
                   far_unseen_size=int(untouched.sum()), far_unseen_false=int((untouched & (t < SILENT)).sum()))
        require(row["far_size"] == row["far_probes"]+row["far_unseen_size"] and
                row["far"] == row["far_probe_false"]+row["far_unseen_false"], "far partition")
        for label, other in BASES.items():
            ref = first[other, p] < SILENT
            hit = t < SILENT
            diff = dict(false_corrected=int((untouched & ref & ~hit).sum()),
                        false_introduced=int((untouched & ~ref & hit).sum()),
                        false_both=int((untouched & hit & ref).sum()))
            require(row["far_unseen_false"] == diff["false_both"]+diff["false_introduced"],
                    (arm, label, "far errors outside training"))
            row["far_unseen_vs_"+label] = diff
    if p in HELD:
        known, equal, previous = exclusions[p]
        fresh = ~(known | equal)
        false = far & (t < SILENT)
        row.update(matched_training=int((pos & known).sum()), same_at_xy=int((pos & equal).sum()),
                   matched_both=int((pos & known & equal).sum()),
                   matched_missed=int((miss & known).sum()), unmatched=int((pos & ~known).sum()),
                   unmatched_missed=int((miss & ~known).sum()))
        filtered(row, "fresh", fresh, miss, false, first, arm, p, pos, far)
        row["fresh_corner_misses"] = int((miss & corners & fresh).sum())
        require(row["fresh"]+row["matched_training"]+row["same_at_xy"]-row["matched_both"]
                == row["positive"], "joint exclusion")
        if p in PRIMARY:
            strict = fresh & ~previous
            filtered(row, "strict", strict, miss, false, first, arm, p, pos, far)
            row["strict_corner_misses"] = int((miss & corners & strict).sum())
            row.update(previous_at_xy=int((pos & previous).sum()),
                       additionally_removed=int((pos & previous & fresh).sum()),
                       additionally_removed_missed=int((miss & previous & fresh).sum()))
            require(row["fresh"] == row["strict"]+row["additionally_removed"] and
                    row["fresh_missed"] == row["strict_missed"]+row["additionally_removed_missed"],
                    "strict exclusion")
    return row


def check_counts(summary, row, where):
    # Compare independently reconstructed full-grid and paired counts
    # before interpreting the two supplementary front filters.
    for field in ("positive", "early", "late", "silent", "misses", "corners", "far_size",
                  "far", "middle_size", "middle"):
        require(row[field] == summary[field], (where, field, row[field], summary[field]))
    for label in BASES:
        ref = "vs_"+label
        for field, value in row[ref].items():
            require(summary[ref][field] == value, (where, ref, field, value))


def summarize(groups, panels, expected):
    result = {a: {} for a in ARMS}
    for a, p in SCENARIOS:
        row = add(groups[panel][a][p] for panel in panels)
        check_counts(expected[a][p], row, (panels, a, p))
        result[a][p] = row
    return result


def group(root, grid, panel, code, lines, edges, same, previous, counts, expected):
    start, cycle = PANELS[panel]
    training = set()
    pos = np.zeros(SHAPE, dtype=bool)
    far = np.ones_like(pos)
    corners = np.zeros_like(pos)
    probes = np.zeros_like(pos)
    centers = [(x-41, y-81) for x, y in zip(cycle, cycle[1:]+cycle[:1], strict=True)]
    first = np.full((len(SCENARIOS), *SHAPE), SILENT, dtype=np.int16)
    for i, (u, v) in enumerate(centers, start):
        key = f"T{code}{i:02d}"
        examples = far_examples(u, v, centers)
        for point in examples.values():
            probes[point] = True
        pos[u-20:u+21, v-20:v+21] = True
        for dx, dy in CORNERS.values():
            corners[u+dx, v+dy] = True
        far[max(0, u-59):u+60, max(0, v-59):v+60] = False
        data = grid[key]
        require(data.shape == first.shape and np.issubdtype(data.dtype, np.integer)
                and data.min() >= 0 and data.max() <= SILENT, key+" grid")
        np.minimum(first, data, out=first)
        training.update(direct(root/key, code, u, v, data, lines, counts, examples))
    require(not (probes & ~far).any(), panel+" training probes outside far region")
    require(pos.sum() == 4*41**2 and corners.sum() == 16 and not (far & pos).any(), panel+" masks")
    omit = {p: (repeated(edges, p, training), same[p], previous.get(p)) for p in HELD}
    responses = dict(zip(SCENARIOS, first, strict=True))
    result = {a: {} for a in ARMS}
    for arm, p in SCENARIOS:
        row = count(responses, arm, p, pos, far, corners, omit, probes)
        check_counts(expected[arm][p], row, (code, panel, arm, p))
        result[arm][p] = row
        counts["group_checks"] += 1
    return result


def aggregate_shifts(patterns, sets, totals):
    result = {}
    for kind, by_gain in {**sets, "all": totals}.items():
        panels = len(PANELS if kind == "all" else SETS[kind])
        summary = result[kind] = {}
        for arm in ARMS:
            row = add(by_gain[g][arm][p] for g in GAINS for p in patterns)
            require(row["positive"] == len(GAINS)*panels*len(patterns)*4*41**2,
                    (kind, arm, patterns, "held-out size"))
            summary[arm] = row
            print("primary" if patterns == PRIMARY else "previous", kind, arm,
                  row["positive"], row["misses"], row["far"], row["fresh"], row["fresh_missed"],
                  row.get("strict"), row.get("strict_missed"))
    return result


def main():
    dest = ROOT/"transfer16.json"
    require(not dest.exists(), "choose a clean transfer report path")
    report = json.loads((ROOT/"maps16.json").read_text())
    require(report["ok"] and all(json.loads((ROOT/(stage+".json")).read_text())["ok"]
                                 for stage in ("train", "test")), "prior checks failed")
    require(report["scenarios"] == list(map(list, SCENARIOS)), "scenario order")
    ids = {f"T{gain}{i:02d}" for gain in GAINS for start, _ in PANELS.values()
           for i in range(start, start+4)}
    lines = {(code, j, d): inputs(a, d, gain) for code, gain in GAINS.items()
             for j, a in enumerate((12, 73)) for d in range(6)}
    counts = Counter()
    groups, totals = {}, {}
    sets = {s: {} for s in SETS}
    with np.load(ROOT/"grid16.npz", allow_pickle=False) as archive:
        require(set(archive.files) == ids and len(ids) == 32, "transition coverage")
        for code in GAINS:
            edges, same, previous = signal_masks(lines, code)
            groups[code] = {}
            for panel in PANELS:
                require(shutil.disk_usage(ROOT).free >= 33 * 2**30, "comparison host disk reserve")
                groups[code][panel] = group(ROOT, archive, panel, code, lines, edges, same, previous,
                                            counts, report["groups"][code][panel])
                print(code, panel, "checked", flush=True)
            for s, panels in SETS.items():
                sets[s][code] = summarize(groups[code], panels, report["sets"][s][code])
            totals[code] = summarize(groups[code], tuple(PANELS), report["totals"][code])

    require(counts["training_records"] == 32*30+counts["far_records"] and
            counts["train_lines"] == 2*(32*20+counts["far_records"]) and
            counts["group_checks"] == 936 and counts["direct_matches"] == 14976 and
            counts["test_records"] == counts["operating_pairs"]*52 and
            counts["test_lines"] == 2*counts["test_records"], "record coverage")
    primary = aggregate_shifts(PRIMARY, sets, totals)
    previous = aggregate_shifts(PREVIOUS, sets, totals)
    baseline = {kind: {a: add(data[g][a]["00"] for g in GAINS) for a in ARMS}
                for kind, data in {**sets, "all": totals}.items()}
    for kind, rows in baseline.items():
        for arm, row in rows.items():
            print("baseline", kind, arm, row["far_probes"], row["far_probe_false"],
                  row["far_unseen_size"], row["far_unseen_false"])
    with dest.open("x", encoding="utf-8") as f:
        json.dump(dict(ok=True, **counts, groups=groups, sets=sets, totals=totals,
                       primary=primary, previous=previous, baseline=baseline,
                       primary_patterns=PRIMARY, previous_patterns=PREVIOUS,
                       strict_additional_patterns=PREVIOUS+EARLIER, known_patterns=KNOWN,
                       note="Fresh excludes training and same-coordinate development matches. "
                            "Strict also excludes earlier control conditions at those coordinates. "
                            "Baseline far_unseen excludes the distinct training far coordinates."),
                  f, indent=2, allow_nan=False)
        f.write("\n")
    print(dict(counts))


if __name__ == "__main__":
    main()
