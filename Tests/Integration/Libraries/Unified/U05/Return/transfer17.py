"""U05.17. Independent group counts and rising-edge exclusions by physical gain.

From U05-17 on user-X99 after check17.py and maps17.py:
PYTHONPATH=tools:../U05-16/tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools python3 tools/transfer17.py

All raw counts include every assigned condition. Fresh excludes a match to
any training pair at the actual gain, even in the opposite direction. Gate
and k2 on return address exposure in this direction alone. Strict versions
also exclude shifts indistinguishable from 00 at the same coordinates.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import shutil

import numpy as np

from maps17 import inputs
from prior_terminal import audit, require
from transfer14 import add, difference, repeated, rises, table
from transfer15 import same_coordinates, verify_lines
from transfer16 import far_examples


ROOT = Path("work/series17")
PANELS = {"P37": (37, (126, 342, 216, 443)), "P53": (53, (148, 350, 237, 425)),
          "P65": (65, (137, 376, 252, 451)), "P69": (69, (184, 428, 278, 339)),
          "P73": (73, (214, 403, 317, 161))}
SETS = {"old": ("P37", "P53"), "new": ("P65", "P69", "P73")}
GAINS = {"12": 1.2, "16": 1.6}
OTHER = {"12": "16", "16": "12"}
ARMS = ("F", "JF", "G", "H")
DESIGNS = ("R00", "J01", "J02")
KNOWN = ("00", "10", "01", "20", "02")
PREVIOUS = ("50", "05", "41", "14", "32", "23")
PRIMARY = ("60", "06", "33")
RETURN = ("b10", "b01", "b20", "b02")
REPEATS = {"w00": "00", "r00": "back"}
TEST = ("00", *PREVIOUS, *PRIMARY, "back", *RETURN, *REPEATS)
CORNERS = {"mm": (-20, -20), "mp": (-20, 20), "pm": (20, -20), "pp": (20, 20)}
SCENARIOS = tuple(product(ARMS, TEST))
SHAPE = (459, 419)
SILENT = 1600


def space():
    require(shutil.disk_usage(ROOT).free >= 33*2**30, "comparison host disk reserve")


def condition(code, name):
    """The scenario label encodes the direction, the numeric part the delays."""
    name = REPEATS.get(name, name)
    if name == "back":
        return OTHER[code], "00"
    if name in RETURN:
        return OTHER[code], name[1:]
    return code, name


def transmitted(rows):
    return {(rises(x[:, 2]), rises(x[:, 3])) for x in rows.values()}


def training(code, i, u, v, probes, lines, counts):
    """Read signals *at* this gain, including the other transition's gate.

    Paths downstream of the active segments cannot change these signals.
    Cross-check the candidate records before using one common mask.
    """
    folder = ROOT/f"T{code}{i:02d}"
    reverse = ROOT/f"T{OTHER[code]}{i:02d}"
    gate_names = {"00"+c for c in CORNERS}
    anchor_names = {"center", "quiet", "lineA", "lineB", *(f"drop{k}" for k in range(1, 7)),
                    *gate_names}
    names = {*anchor_names, *(p+c for p, c in product(KNOWN, CORNERS)), *probes}
    anchor = audit.read_traces(ROOT/f"W{code}{i:02d}"/"anchor.tsv", anchor_names, header=False)
    train = audit.read_traces(folder/"R00/train.tsv", names, header=False)
    gate = audit.read_traces(reverse/"R00/return.tsv", gate_names, header=False)
    for name in anchor_names:
        require(np.array_equal(anchor[name][:, :4], train[name][:, :4]), (folder.name, name, "K2 input"))
    for name in gate_names:
        require(np.array_equal(gate[name][:, :4], train[name][:, :4]), (reverse.name, name, "gate input"))
    for d in DESIGNS[1:]:
        for path, ref in ((folder/d/"train.tsv", train), (reverse/d/"return.tsv", gate)):
            records = audit.read_traces(path, set(ref), header=False)
            for name, x in records.items():
                require(np.array_equal(x[:, :4], ref[name][:, :4]), (path, name, "candidate input"))
            counts["candidate_input_matches"] += len(records)
    for pattern, corner in product(KNOWN, CORNERS):
        verify_lines(train[pattern+corner], lines, code, u, v, pattern, corner, folder.name)
        counts["train_lines"] += 2
    for label, (r, c) in probes.items():
        raw = train[label]
        for j, index in enumerate((r, c)):
            waveform = np.frombuffer(lines[code, j, 0][index], dtype=np.uint8)
            require(np.array_equal(raw[:, 2+j], waveform), (folder.name, label, "far transmission"))
            source = np.zeros(SILENT, dtype=np.uint8)
            for onset in ((20, r+41, 520), (60, c+81, 520))[j]:
                source[onset:onset+20] = 1
            require(np.array_equal(raw[:, j], source), (folder.name, label, "far stimulus"))
            counts["train_lines"] += 1
    counts["far_records"] += len(probes)
    counts["training_records"] += len(train)
    counts["anchor_records"] += len(anchor)
    counts["gate_records"] += len(gate)
    return transmitted(train), transmitted(anchor), transmitted(gate)


def direct(folder, code, u, v, data, lines, counts):
    selected = {}
    for arm, design, threshold in table(folder/"arms.tsv", "arm design threshold"):
        require(arm not in selected, folder.name+" duplicate rule")
        selected[arm] = design, float(threshold)
    require(set(selected) == set(ARMS), folder.name+" arms")
    owners, by_pair = {}, {}
    for a in ARMS:
        design, threshold = selected[a]
        require(design in DESIGNS and 0. < threshold <= 1., folder.name+" decision")
        owners[a] = by_pair.setdefault((design, threshold), a)
    counts["operating_pairs"] += len(by_pair)
    measured = {a+p+c for a, p, c in product(by_pair.values(), TEST, CORNERS)}
    traces = audit.read_traces(folder/"test.tsv", measured, header=False)
    counts["test_records"] += len(traces)
    for a, p in product(ARMS, REPEATS):
        base = REPEATS[p]
        require(np.array_equal(data[SCENARIOS.index((a, p))], data[SCENARIOS.index((a, base))]),
                (folder.name, a, p, "repeat grid"))
        counts["repeat_maps"] += 1
        if owners[a] == a:
            for c in CORNERS:
                require(np.array_equal(traces[a+p+c], traces[a+base+c]), (folder.name, a, p, c, "repeat trace"))
                counts["repeat_traces"] += 1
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
            actual, shift = condition(code, p)
            verify_lines(obs, lines, actual, u, v, shift, c, folder.name)
            counts["test_lines"] += 2
        counts["direct_matches"] += 1
    require(seen == set(product(ARMS, TEST, CORNERS)), folder.name+" control coverage")


def exclusions(code, pattern, edges, shared, trained, corners):
    gain, shift = condition(code, pattern)
    all_inputs, anchor, gate = trained[gain]
    fresh = ~repeated(edges[gain], shift, all_inputs)
    keep = {"fresh": fresh}
    if gain != code:
        # Only the observations used on this return, with and without
        # shared K2 preparation. Neither rule sees the opposite search.
        novel = ~repeated(edges[gain], shift, gate)
        if pattern == "back":
            novel &= ~corners
        keep["gate"] = novel
        keep["k2"] = novel & ~repeated(edges[gain], shift, anchor)
        require(not (fresh & ~keep["k2"]).any(), (code, pattern, "exclusion order"))
    if shift != "00":
        equal = shared[gain][shift]
        for tag, mask in list(keep.items()):
            keep["strict" if tag == "fresh" else tag+"_strict"] = mask & ~equal
    else:
        equal = np.zeros_like(corners)
        require(not (fresh & corners).any(), (code, pattern, "trained corners"))
    return keep, equal


def pairs(first, arm, pattern, pos, far):
    return {"vs_"+other: difference(first[other, pattern], first[arm, pattern], pos, far)
            for other in ARMS}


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
    if p in ("00", "back"):
        untouched = far & ~probes
        row.update(far_probes=int(probes.sum()), far_probe_false=int((probes & (t < SILENT)).sum()),
                   far_unseen_size=int(untouched.sum()), far_unseen_false=int((untouched & (t < SILENT)).sum()))
        require(row["far_size"] == row["far_probes"]+row["far_unseen_size"] and
                row["far"] == row["far_probe_false"]+row["far_unseen_false"], "far partition")
        for other in ARMS:
            ref = first[other, p] < SILENT
            hit = t < SILENT
            diff = dict(false_corrected=int((untouched & ref & ~hit).sum()),
                        false_introduced=int((untouched & ~ref & hit).sum()),
                        false_both=int((untouched & hit & ref).sum()))
            require(row["far_unseen_false"] == diff["false_both"]+diff["false_introduced"],
                    (arm, other, "far errors outside training"))
            row["far_unseen_vs_"+other] = diff
    masks, equal = exclusions
    known = ~masks["fresh"]
    false = far & (t < SILENT)
    row.update(matched_training=int((pos & known).sum()), same_at_xy=int((pos & equal).sum()),
               matched_both=int((pos & known & equal).sum()), matched_missed=int((miss & known).sum()))
    for tag, mask in masks.items():
        filtered(row, tag, mask, miss, false, first, arm, p, pos, far)
        row[tag+"_corner_misses"] = int((miss & corners & mask).sum())
    require(row["fresh"]+row["matched_training"] == row["positive"] and
            row["fresh_missed"]+row["matched_missed"] == row["misses"], (p, "training exclusion"))
    if "strict" in masks:
        row.update(additionally_removed=row["fresh"]-row["strict"],
                   additionally_removed_missed=row["fresh_missed"]-row["strict_missed"])
        require(row["additionally_removed"] == row["same_at_xy"]-row["matched_both"],
                (p, "same-coordinate exclusion"))
    return row


def check_counts(summary, row, where):
    # Compare independently reconstructed full-grid and paired counts
    # before interpreting the supplementary front filters.
    for field in ("positive", "early", "late", "silent", "misses", "corners", "far_size",
                  "far", "middle_size", "middle"):
        require(row[field] == summary[field], (where, field, row[field], summary[field]))
    for label in ARMS:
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


def panel_inputs(panel, lines, counts):
    start, cycle = PANELS[panel]
    centers = [(x-41, y-81) for x, y in zip(cycle, cycle[1:]+cycle[:1], strict=True)]
    pos = np.zeros(SHAPE, dtype=bool)
    far = np.ones_like(pos)
    corners = np.zeros_like(pos)
    probes = np.zeros_like(pos)
    trained = {g: (set(), set(), set()) for g in GAINS}
    for i, (u, v) in enumerate(centers, start):
        examples = far_examples(u, v, centers)
        for point in examples.values():
            probes[point] = True
        pos[u-20:u+21, v-20:v+21] = True
        for dx, dy in CORNERS.values():
            corners[u+dx, v+dy] = True
        far[max(0, u-59):u+60, max(0, v-59):v+60] = False
        for code in GAINS:
            train, anchor, gate = training(code, i, u, v, examples, lines, counts)
            all_pairs, k2_pairs, gate_pairs = trained[code]
            all_pairs.update(train, anchor, gate)
            k2_pairs.update(anchor)
            gate_pairs.update(gate)
    require(not (probes & ~far).any(), panel+" training probes outside far region")
    require(pos.sum() == 4*41**2 and corners.sum() == 16 and not (far & pos).any(), panel+" masks")
    return centers, pos, far, corners, probes, trained


def group(grid, panel, code, inputs_for_panel, lines, edges, shared, counts, expected):
    centers, pos, far, corners, probes, trained = inputs_for_panel
    first = np.full((len(SCENARIOS), *SHAPE), SILENT, dtype=np.int16)
    for i, (u, v) in enumerate(centers, PANELS[panel][0]):
        key = f"T{code}{i:02d}"
        data = grid[key]
        require(data.shape == first.shape and np.issubdtype(data.dtype, np.integer)
                and data.min() >= 0 and data.max() <= SILENT, key+" grid")
        np.minimum(first, data, out=first)
        direct(ROOT/key, code, u, v, data, lines, counts)
    responses = dict(zip(SCENARIOS, first, strict=True))
    result = {a: {} for a in ARMS}
    for p in TEST:
        if p not in REPEATS:
            masks = exclusions(code, p, edges, shared, trained, corners)
        for arm in ARMS:
            if p in REPEATS:
                # The full traces and individual maps have already been
                # checked for equality. Keep repeats out of all aggregates.
                row = result[arm][REPEATS[p]]
            else:
                row = count(responses, arm, p, pos, far, corners, masks, probes)
            check_counts(expected[arm][p], row, (code, panel, arm, p))
            result[arm][p] = row
            counts["group_checks"] += 1
    return result


def aggregate(label, patterns, sets, totals):
    result = {}
    for kind, by_gain in {**sets, "all": totals}.items():
        panels = len(PANELS if kind == "all" else SETS[kind])
        summary = result[kind] = {}
        for arm in ARMS:
            row = add(by_gain[g][arm][p] for g in GAINS for p in patterns)
            require(row["positive"] == len(GAINS)*panels*len(patterns)*4*41**2,
                    (kind, arm, patterns, "held-out size"))
            summary[arm] = row
            print(label, kind, arm, row["positive"], row["misses"], row["far"],
                  row["fresh"], row["fresh_missed"], row.get("strict"), row.get("strict_missed"))
    return result


def main():
    space()
    dest = ROOT/"transfer17.json"
    require(not dest.exists(), "choose a clean transfer report path")
    report = json.loads((ROOT/"maps17.json").read_text())
    require(report["ok"] and all(json.loads((ROOT/(stage+".json")).read_text())["ok"]
                                 for stage in ("train", "test")), "prior checks failed")
    require(report["scenarios"] == list(map(list, SCENARIOS)) and report["repeats"] == REPEATS,
            "scenario order")
    ids = {f"T{gain}{i:02d}" for gain in GAINS for start, _ in PANELS.values()
           for i in range(start, start+4)}
    lines = {(code, j, d): inputs(a, d, gain) for code, gain in GAINS.items()
             for j, a in enumerate((12, 73)) for d in range(7)}
    edges = {g: {(j, d): [rises(np.frombuffer(x, dtype=np.uint8)) for x in lines[g, j, d]]
                 for j in (0, 1) for d in range(7)} for g in GAINS}
    shifts = PREVIOUS + PRIMARY + tuple(p[1:] for p in RETURN)
    shared = {g: same_coordinates(edges[g], shifts, ("00",)) for g in GAINS}
    counts = Counter()
    groups = {g: {} for g in GAINS}
    totals, sets = {}, {s: {} for s in SETS}
    with np.load(ROOT/"grid17.npz", allow_pickle=False) as archive:
        require(set(archive.files) == ids and len(ids) == 40, "transition coverage")
        for panel in PANELS:
            space()
            data = panel_inputs(panel, lines, counts)
            for code in GAINS:
                space()
                groups[code][panel] = group(archive, panel, code, data, lines, edges, shared,
                                            counts, report["groups"][code][panel])
                print(code, panel, "checked", flush=True)
    for code in GAINS:
        for s, panels in SETS.items():
            sets[s][code] = summarize(groups[code], panels, report["sets"][s][code])
        totals[code] = summarize(groups[code], tuple(PANELS), report["totals"][code])
    require(counts["training_records"] == 40*30+counts["far_records"] and
            counts["train_lines"] == 2*(40*20+counts["far_records"]) and
            counts["anchor_records"] == 40*14 and counts["gate_records"] == 40*4 and
            counts["candidate_input_matches"] == 2*(counts["training_records"]+counts["gate_records"]),
            "exposure coverage")
    require(counts["group_checks"] == 680 and counts["direct_matches"] == report["direct_matches"] == 10880 and
            counts["operating_pairs"] == report["distinct_pairs"] and
            counts["test_records"] == report["distinct_direct_matches"] == counts["operating_pairs"]*68 and
            counts["repeat_maps"] == report["repeat_maps"] == 320 and
            counts["repeat_traces"] == counts["operating_pairs"]*8 and
            counts["test_lines"] == 2*counts["test_records"], "record coverage")
    patterns = dict(primary=PRIMARY, previous=PREVIOUS, baseline=("00",),
                    back=("back",), return_shifts=RETURN)
    combined = {k: aggregate(k, seq, sets, totals) for k, seq in patterns.items()}
    space()
    with dest.open("x", encoding="utf-8") as f:
        json.dump(dict(ok=True, **counts, groups=groups, sets=sets, totals=totals, **combined,
                       primary_patterns=PRIMARY, previous_patterns=PREVIOUS, return_patterns=RETURN,
                       known_patterns=KNOWN, repeats=REPEATS,
                       note="Fresh excludes every training, K2 or gate pair at the actual gain. "
                            "Gate excludes only return probes. K2 also removes the shared anchors. "
                            "Back excludes corner coordinates under both return filters. "
                            "Strict versions additionally exclude same-coordinate 00 matches for shifts. "
                            "Aggregates omit repeats. Record counts for training and gates use R00, "
                            "with candidate inputs checked independently."),
                  f, indent=2, allow_nan=False)
        f.write("\n")
    space()
    print(dict(counts))


if __name__ == "__main__":
    main()
