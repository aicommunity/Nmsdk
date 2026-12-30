"""U05.14 independent group and pulse-synapse transfer audit.

On user-X99 from U05-14, after check14.py and maps14.py:
PYTHONPATH=../U05-13/tools:../U05-12/tools python3 tools/transfer14.py

Match ordered rising ticks on both active outputs. The exclusion set is
identical for all rules. It covers the 30 recorded inputs of every group
member as well as all five non-control shifts at the same coordinates.
"""
import csv
from collections import Counter
from itertools import product
import json
from pathlib import Path
import shutil

import numpy as np

from maps14 import inputs
from prior_terminal import audit, require


ROOT = Path("work/series14")
PANELS = {"P09": (9, (132, 363, 242, 458)), "P25": (25, (111, 269, 199, 471)),
          "P29": (29, (117, 338, 204, 465)), "P33": (33, (144, 402, 213, 306))}
SETS = {"old": ("P09", "P25"), "new": ("P29", "P33")}
GAINS = {"12": 1.2, "16": 1.6}
ARMS = ("R", "AM", "AG", "DM", "DG", "JM", "JG")
KNOWN = ("00", "10", "01", "20", "02")
HELD = ("30", "03", "21", "12")
TEST = ("00", *HELD, "back")
CORNERS = {"mm": (-20, -20), "mp": (-20, 20), "pm": (20, -20), "pp": (20, 20)}
SCENARIOS = list(product(ARMS, TEST))
SHAPE = (459, 419)
SILENT = 1600


def table(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, delimiter="\t")
        require(next(reader, None) == fields.split(), str(path)+" header")
        for row in reader:
            require(len(row) == len(fields.split()), str(path)+" width")
            yield row


def rises(signal):
    bits = np.asarray(signal, dtype=np.int8)
    return tuple(map(int, np.flatnonzero((bits == 1) & ~np.r_[False, bits[:-1] == 1])))


def signal_masks(lines, code):
    """Build the same-coordinate exclusion for every pair on each grid."""
    edges = {(j, d): [rises(np.frombuffer(x, dtype=np.uint8)) for x in lines[code, j, d]]
             for j in (0, 1) for d in range(4)}
    same = {p: np.zeros(SHAPE, dtype=bool) for p in HELD}
    for p, q in product(HELD, KNOWN):
        matches = [np.array([a == b for a, b in zip(edges[j, int(p[j])], edges[j, int(q[j])],
                                                    strict=True)]) for j in (0, 1)]
        same[p] |= matches[0][:, None] & matches[1][None, :]
    return edges, same


def repeated(edges, pattern, training):
    """Match both transmitted lines jointly, including at other coordinates."""
    matches = np.zeros(SHAPE, dtype=bool)
    for left, right in training:
        rows = [i for i, t in enumerate(edges[0, int(pattern[0])]) if t == left]
        cols = [i for i, t in enumerate(edges[1, int(pattern[1])]) if t == right]
        if rows and cols:
            matches[np.ix_(rows, cols)] = True
    return matches


def verify_lines(trace, lines, code, u, v, pattern, corner, name):
    dx, dy = CORNERS[corner]
    if pattern == "back":
        code, pattern = ("16" if code == "12" else "12"), "00"
    for j, index in enumerate((u+dx, v+dy)):
        expected = lines[code, j, int(pattern[j])][index]
        require(np.array_equal(trace[:, 2+j], np.frombuffer(expected, dtype=np.uint8)),
                name+" transmitted levels")


def direct(folder, code, u, v, data, lines, counts):
    names = {"center", "quiet", "lineA", "lineB", *(f"drop{i}" for i in range(1, 7)),
             *(p+c for p, c in product(KNOWN, CORNERS))}
    train = audit.read_traces(folder/"R00/train.tsv", names, header=False)
    for pattern, corner in product(KNOWN, CORNERS):
        verify_lines(train[pattern+corner], lines, code, u, v, pattern, corner, folder.name)
        counts["train_lines"] += 2
    training = {(rises(x[:, 2]), rises(x[:, 3])) for x in train.values()}
    counts["training_records"] += len(train)

    selected = {}
    for arm, design, threshold in table(folder/"arms.tsv", "arm design threshold"):
        require(arm not in selected, folder.name+" duplicate rule")
        selected[arm] = design, float(threshold)
    require(set(selected) == set(ARMS), folder.name+" arms")
    owners, by_design, thresholds = {}, {}, {}
    for a in ARMS:
        d, th = selected[a]
        owners[a] = by_design.setdefault(d, a)
        require(thresholds.setdefault(d, th) == th, folder.name+" shared threshold")
    measured = {a+p+c for a, p, c in product(by_design.values(), TEST, CORNERS)}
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


def difference(ref, current, pos, far):
    fields = {}
    for key, mask, left, right in (("miss", pos, (ref < 520) | (ref > 1020),
                                   (current < 520) | (current > 1020)),
                                  ("false", far, ref < SILENT, current < SILENT)):
        fields[key+"_corrected"] = int(np.count_nonzero(mask & left & ~right))
        fields[key+"_introduced"] = int(np.count_nonzero(mask & ~left & right))
        fields[key+"_both"] = int(np.count_nonzero(mask & left & right))
    return fields


def count(first, arm, p, pos, far, exclusions):
    t = first[arm, p]
    tp = t[pos]
    row = dict(positive=int(tp.size), misses=int(np.count_nonzero((tp < 520) | (tp > 1020))),
               early=int(np.count_nonzero(tp < 520)), late=int(np.count_nonzero((tp > 1020) & (tp < SILENT))),
               silent=int(np.count_nonzero(tp == SILENT)), far_size=int(far.sum()),
               far=int(np.count_nonzero(t[far] < SILENT)), middle_size=int((~(pos | far)).sum()),
               middle=int(np.count_nonzero(t[~(pos | far)] < SILENT)))
    refs = {"R": "R"}
    if arm.endswith("G"):
        refs["M"] = arm[0]+"M"
    for label, other in refs.items():
        row["vs_"+label] = difference(first[other, p], t, pos, far)
    if p in HELD:
        known, equal = exclusions[p]
        fresh = ~(known | equal)
        miss = pos & ((t < 520) | (t > 1020))
        false = far & (t < SILENT)
        row.update(matched_training=int((pos & known).sum()), same_at_xy=int((pos & equal).sum()),
                   matched_both=int((pos & known & equal).sum()),
                   matched_missed=int((miss & known).sum()), unmatched=int((pos & ~known).sum()),
                   unmatched_missed=int((miss & ~known).sum()), fresh=int((pos & fresh).sum()),
                   fresh_missed=int((miss & fresh).sum()), fresh_far=int((far & fresh).sum()),
                   fresh_false=int((false & fresh).sum()))
        require(row["fresh"]+row["matched_training"]+row["same_at_xy"]-row["matched_both"]
                == row["positive"], "joint exclusion")
        for label, other in refs.items():
            row["fresh_vs_"+label] = difference(first[other, p], t, pos & fresh, far & fresh)
    return row


def check_counts(summary, row, where):
    # The independent mask and paired counts must agree before the
    # more restrictive effective-transfer counts can be used.
    for field in ("positive", "early", "late", "silent", "misses", "far_size",
                  "far", "middle_size", "middle"):
        require(row[field] == summary[field], (where, field, row[field], summary[field]))
    for ref in ("vs_R", "vs_M"):
        if ref in row:
            for field, value in row[ref].items():
                require(summary[ref][field] == value, (where, ref, field, value))


def add(items):
    rows = list(items)
    return {k: (add(r[k] for r in rows) if isinstance(example, dict)
                else sum(r[k] for r in rows)) for k, example in rows[0].items()}


def summarize(groups, panels, expected):
    result = {a: {} for a in ARMS}
    for a, p in SCENARIOS:
        row = add(groups[panel][a][p] for panel in panels)
        check_counts(expected[a][p], row, (panels, a, p))
        result[a][p] = row
    return result


def group(root, grid, panel, code, lines, edges, same, counts, expected):
    start, cycle = PANELS[panel]
    training = set()
    pos = np.zeros(SHAPE, dtype=bool)
    far = np.ones_like(pos)
    first = np.full((len(SCENARIOS), *SHAPE), SILENT, dtype=np.int16)
    for i, (x, y) in enumerate(zip(cycle, cycle[1:]+cycle[:1], strict=True), start):
        key = f"T{code}{i:02d}"
        u, v = x-41, y-81
        pos[u-20:u+21, v-20:v+21] = True
        far[max(0, u-59):u+60, max(0, v-59):v+60] = False
        data = grid[key]
        require(data.shape == first.shape and np.issubdtype(data.dtype, np.integer)
                and data.min() >= 0 and data.max() <= SILENT, key+" grid")
        np.minimum(first, data, out=first)
        training.update(direct(root/key, code, u, v, data, lines, counts))
    require(pos.sum() == 4*41**2 and not (far & pos).any(), panel+" masks")
    omit = {p: (repeated(edges, p, training), same[p]) for p in HELD}
    responses = dict(zip(SCENARIOS, first, strict=True))
    result = {a: {} for a in ARMS}
    for arm, p in SCENARIOS:
        row = count(responses, arm, p, pos, far, omit)
        check_counts(expected[arm][p], row, (code, panel, arm, p))
        result[arm][p] = row
        counts["group_checks"] += 1
    return result


def main():
    dest = ROOT/"transfer14.json"
    require(not dest.exists(), "choose a clean transfer report path")
    report = json.loads((ROOT/"maps14.json").read_text())
    require(report["ok"] and all(json.loads((ROOT/(stage+".json")).read_text())["ok"]
                                 for stage in ("train", "test")), "prior checks failed")
    require(report["scenarios"] == list(map(list, SCENARIOS)), "scenario order")
    ids = {f"T{gain}{i:02d}" for gain in GAINS for start, _ in PANELS.values()
           for i in range(start, start+4)}
    lines = {(code, j, d): inputs(a, d, gain) for code, gain in GAINS.items()
             for j, a in enumerate((12, 73)) for d in range(4)}
    counts = Counter()
    groups, totals = {}, {}
    sets = {s: {} for s in SETS}
    with np.load(ROOT/"grid14.npz", allow_pickle=False) as archive:
        require(set(archive.files) == ids and len(ids) == 32, "transition coverage")
        for code in GAINS:
            edges, same = signal_masks(lines, code)
            groups[code] = {}
            for panel in PANELS:
                require(shutil.disk_usage(ROOT).free >= 33 * 2**30, "comparison host disk reserve")
                groups[code][panel] = group(ROOT, archive, panel, code, lines, edges, same,
                                            counts, report["groups"][code][panel])
                print(code, panel, "checked", flush=True)
            for s, panels in SETS.items():
                sets[s][code] = summarize(groups[code], panels, report["sets"][s][code])
            totals[code] = summarize(groups[code], tuple(PANELS), report["totals"][code])

    require(counts["training_records"] == 32*30 and counts["train_lines"] == 32*20*2 and
            counts["group_checks"] == 336 and counts["direct_matches"] == 5376 and
            counts["test_lines"] == 2*counts["test_records"], "record coverage")
    held = {s: {a: add(result[g][a][p] for g in GAINS for p in HELD) for a in ARMS}
            for s, result in {**sets, "all": totals}.items()}
    for s, rows in held.items():
        for arm, row in rows.items():
            require(row["positive"] == (2 if s == "all" else 1)*2*2*4*4*41**2,
                    (s, arm, "held-out size"))
            print(s, arm, row["positive"], row["misses"], row["far"], row["matched_training"],
                  row["same_at_xy"], row["fresh"], row["fresh_missed"], row["fresh_false"])
    with dest.open("x", encoding="utf-8") as f:
        json.dump(dict(ok=True, **counts, groups=groups, sets=sets, totals=totals, held=held,
                       held_patterns=HELD, known_patterns=KNOWN,
                       note="Fresh removes the union of joint training matches and same-coordinate matches."),
                  f, indent=2, allow_nan=False)
        f.write("\n")
    print(dict(counts))


if __name__ == "__main__":
    main()
