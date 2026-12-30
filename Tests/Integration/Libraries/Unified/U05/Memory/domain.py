"""Stationary U05.09 interval replay for user-X99.

Use U05.07 delays and initial paths, verify Q against U05.08, then
compare the W trajectories at the 56 measured gain/target pairs.
No thresholds or receiver maps are inferred for the extended domain.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from settings import centers


HERE = Path("domain")
OLD = Path("../U05-07/domain/domain.npz")
CONTROL = Path("../U05-08/domain/domain.npz")
ROOT = Path("work/series09")
CODES = ("12", "16")
BUDGET = 40


def require(condition, label):
    if not condition:
        raise ValueError(label)


def save(path, data):
    with (HERE/path).open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def bounds():
    with Path("protocol/bounds.tsv").open(encoding="utf-8-sig", newline="") as src:
        items = list(csv.reader(src, delimiter="\t"))
    require(len(items) == 2 and {r[0] for r in items} == set(CODES), "gain coverage")
    pairs = {code: (int(lo), int(hi)) for code, lo, hi in items}
    require(all(0 < lo <= hi < 4*lo for lo, hi in pairs.values()), "invalid initial intervals")
    return pairs


def check_domain(x, y, control):
    require(x.shape == y.shape == (158801,) and np.issubdtype(x.dtype, np.integer)
            and np.issubdtype(y.dtype, np.integer), "domain dimensions")
    require(np.array_equal(x, control["x"]) and np.array_equal(y, control["y"]), "Q index order")
    require(61 <= x.min() <= x.max() <= 479 and 101 <= y.min() <= y.max() <= 479
            and len(np.unique((x.astype(np.int64)-61)*379+y-101)) == len(x), "domain")
    samples = {}
    for i in range(1, 29):
        u, v = centers(i)[i]
        pos, = np.flatnonzero((x == u) & (y == v))
        samples[f"{i:02d}"] = pos
    return samples


def check_interval(lo, hi, demand):
    valid = ((lo > 0) & (lo <= hi) & (hi < 4*lo)) | ((lo == 0) & (hi == 0))
    require((valid & (lo <= demand) & (demand <= hi)).all(), "W interval coverage")


def simulate(base, shifts, samples, initial, code):
    """Run Q and W independently, comparing their paths after each update."""
    n = len(base)
    lo, hi = (np.full(n, value, dtype=np.int32) for value in initial)
    q, w = base.copy(), base.copy()
    cq, cw = np.zeros(n, dtype=np.int32), np.zeros(n, dtype=np.int32)
    count = np.zeros(n, dtype=np.int32)
    joint_q, joint_w = count.copy(), count.copy()
    added_q, added_w = count.copy(), count.copy()
    removed_q, removed_w = count.copy(), count.copy()
    changed, ones, clock_ones = count.copy(), count.copy(), count.copy()
    history = {key: [] for key in samples}
    for t in range(1, BUDGET+1):
        eq = shifts+q-base-cq[:, None]
        ew = shifts+w-base-cw[:, None]
        done = ~(ew != 0).any(axis=1)
        require(np.array_equal(done, (eq == 0).all(axis=1)), "Q/W termination mismatch")
        # Q computes the order of the maximum positive demand. All input
        # delays are below 40, so its largest possible positive bin starts at 32.
        need_q = (eq-q+1).max(axis=1).clip(min=0)
        qbit = np.searchsorted([1, 2, 4, 8, 16, 32], need_q, side="right")
        rise_q = qbit > 0
        inc_q = eq < rise_q[:, None]
        dec_q = eq >= np.left_shift(1, qbit[:, None])

        # W's clock uses only the remembered interval. With a positive
        # lower bound the broadcast selects a bin; in the zero state it
        # announces whether any further edit remains.
        demand = (ew-w+1).clip(min=0)
        check_interval(lo, hi, demand.max(axis=1))
        rise = lo > 0
        signal = np.where(rise, (demand >= 2*lo[:, None]).any(axis=1), ~done)
        upper = rise & signal
        floor = np.where(upper, 2*lo, lo)
        cap = np.where(upper, hi, np.minimum(hi, 2*lo-1)).clip(min=0)
        require(((~rise) | ((floor <= cap) & (cap < 2*floor))).all(), "selected bin")
        inc_w = ew < rise[:, None]
        dec_w = ew > cap[:, None]
        next_lo, next_hi = floor-rise, cap-rise
        new_w = w+inc_w-dec_w
        require(np.array_equal(cq, cw) and np.array_equal(rise, rise_q), "clock agreement")
        require(not (done & rise).any(), "early stop with positive interval")
        require(not ((count != 0) & ~done).any(), "reactivated terminal state")
        ones += signal
        clock_ones += upper
        for key, pos in samples.items():
            if count[pos]:
                continue
            history[key].append(dict(step=t, offset=int(cw[pos]), next_offset=int(cw[pos]+rise[pos]),
                                     signal=int(signal[pos]), before=w[pos].tolist(),
                                     after=new_w[pos].tolist(), residual=ew[pos].tolist(),
                                     memory_before=[int(lo[pos]), int(hi[pos])],
                                     memory_after=[int(next_lo[pos]), int(next_hi[pos])],
                                     done=bool(done[pos])))
        count[(count == 0) & done] = t
        if done.all():
            break
        joint_q += rise_q & (inc_q | dec_q).any(axis=1)
        joint_w += rise & (inc_w | dec_w).any(axis=1)
        added_q += inc_q.sum(axis=1)
        removed_q += dec_q.sum(axis=1)
        added_w += inc_w.sum(axis=1)
        removed_w += dec_w.sum(axis=1)
        q, w = q+inc_q-dec_q, new_w
        changed += (q != w).any(axis=1)
        cq += rise_q
        cw += rise
        lo, hi = next_lo, next_hi
        require(q.min() >= 1 and w.min() >= 1 and q.max() <= 641 and w.max() <= 641, "length limit")
    require((count > 0).all(), "presentation limit")
    require(np.array_equal(q, w) and np.array_equal(added_q, added_w)
            and np.array_equal(removed_q, removed_w), "Q/W final paths and edits")
    arrays = {"W"+code+"steps": count, "W"+code+"edits": added_w+removed_w,
              "W"+code+"joint": joint_w, "Q"+code+"joint": joint_q,
              "W"+code+"ones": ones, "W"+code+"clock_ones": clock_ones,
              "QW"+code+"different_steps": changed}
    return cw, w, added_w, removed_w, history, arrays


def evaluate(base, shifts, samples, initial, code, prior, control):
    require(base.shape == shifts.shape == (158801, 6), "relay vectors")
    require(np.issubdtype(base.dtype, np.integer) and np.issubdtype(shifts.dtype, np.integer)
            and shifts.min() >= 0 and shifts.max() < BUDGET
            and base.min() >= 1 and base.max() <= 641, "input range")
    base, shifts = base.astype(np.int32), shifts.astype(np.int32)
    clock, b, added, removed, history, arrays = simulate(base, shifts, samples, initial, code)
    count = arrays["W"+code+"steps"]
    edits = arrays["W"+code+"edits"]
    optimum = (shifts-base+1).max(axis=1).clip(min=0)
    goal = base+optimum[:, None]-shifts
    distance = np.abs(goal-base)
    lower = 1+np.maximum(optimum, distance.max(axis=1))
    require(np.array_equal(optimum, prior["offset"+code]) and np.array_equal(clock, optimum)
            and np.array_equal(b, goal), "U05.07 endpoint")
    require(np.array_equal(count, lower) and np.array_equal(edits, distance.sum(axis=1)),
            "time and edit bounds")
    for key, values in (("steps", count), ("edits", edits), ("joint", arrays["Q"+code+"joint"])):
        name = "Q"+code+key
        require(np.array_equal(values, control[name]), "U05.08 "+name)
        arrays[name] = values
    changed = arrays["QW"+code+"different_steps"]
    ones = arrays["W"+code+"ones"]
    clock_ones = arrays["W"+code+"clock_ones"]
    require(np.array_equal(ones-clock_ones, count-clock-1), "W correction phase")
    overlap = {}
    for key, pos in samples.items():
        overlap["W"+code+key] = dict(shifts=shifts[pos].tolist(), history=history[key],
                                     edits=int(edits[pos]), offset=int(clock[pos]),
                                     joint_steps=int(arrays["W"+code+"joint"][pos]),
                                     demonstrations=int(count[pos]))
    masks = {"all": np.ones(len(base), dtype=bool), "equal": np.ptp(shifts, axis=1) == 0,
             "later": ~((base == 1) & (shifts == clock[:, None])).any(axis=1),
             "mixed": (goal > base).any(axis=1) & (goal < base).any(axis=1),
             "no_cuts": (goal >= base).all(axis=1), "long_cut": shifts.max(axis=1) > 2*clock}
    groups = {}
    for group, mask in masks.items():
        if not mask.any():
            continue
        row = groups[group] = {}
        for rule in "QW":
            joint = arrays[rule+code+"joint"]
            row[rule] = dict(cases=int(mask.sum()), demonstrations=int(count[mask].sum()),
                             minimum_time=int(lower[mask].sum()), at_minimum=int((count[mask] == lower[mask]).sum()),
                             edits=int(edits[mask].sum()), extra=int((edits-distance.sum(axis=1))[mask].sum()),
                             added=int(added[mask].sum()), removed=int(removed[mask].sum()),
                             joint=int(joint[mask].sum()), min_steps=int(count[mask].min()),
                             max_steps=int(count[mask].max()))
    diff = arrays["Q"+code+"joint"]-arrays["W"+code+"joint"]
    pairs = dict(QW=dict(equal=len(count), different_paths=int((changed > 0).sum()),
                         different_steps=int(changed.sum()), max_different_steps=int(changed.max()),
                         more_joint_q=int((diff > 0).sum()), more_joint_w=int((diff < 0).sum())))
    bit = dict(total=int(count.sum()), ones=int(ones.sum()), zeros=int((count-ones).sum()),
               clock=int(clock.sum()), clock_ones=int(clock_ones.sum()),
               correction=int((count-clock-1).sum()), confirmations=len(count))
    result = dict(cases=len(count), initial=list(initial), offset_range=[int(clock.min()), int(clock.max())],
                  max_delay=int(shifts.max()), groups=groups, pairs=pairs, signals=bit)
    return result, overlap, arrays


def run():
    report, overlap, combined = {}, {}, {}
    initial = bounds()
    with np.load(OLD, allow_pickle=False) as prior, np.load(CONTROL, allow_pickle=False) as control:
        x, y = prior["x"], prior["y"]
        samples = check_domain(x, y, control)
        combined.update(x=x, y=y)
        for code in CODES:
            result, records, arrays = evaluate(prior["initial"], prior["shifts"+code], samples,
                                               initial[code], code, prior, control)
            report[code] = result
            overlap.update(records)
            combined.update(arrays)
            print(code, result["groups"]["all"], result["pairs"], result["signals"], flush=True)
    save("domain.json", dict(ok=True, profiles=report, overlaps=overlap))
    with (HERE/"domain.npz").open("xb") as f:
        np.savez_compressed(f, **combined)


def check_overlap():
    theory = json.loads((HERE/"domain.json").read_text())["overlaps"]
    native = json.loads((ROOT/"steps.json").read_text())
    expected = {f"W{code}{i:02d}" for code in CODES for i in range(1, 29)}
    require(native["ok"] and set(theory) == expected
            and {k for k in native["models"] if k.startswith("W")} == expected, "W overlap")
    checked = 0
    for key, item in theory.items():
        row = native["models"][key]
        u, v = centers(int(key[-2:]))[int(key[-2:])]
        source = [20, u, 520, 60, v, 520]
        require(row["converged"] and row["minimal"] and source == row["source"] and
                all(value == row[field] for field, value in item.items() if field != "history"), key)
        require(len(item["history"]) == row["demonstrations"] == row["memory_checked"], key+" coverage")
        for recorded, calculated in zip(row["history"], item["history"], strict=True):
            contacts = [t+d+b for t, d, b in zip(source, item["shifts"], calculated["before"], strict=True)]
            require(all(value == recorded[field] for field, value in calculated.items())
                    and recorded["contacts"] == contacts and recorded["signal_recorded"]
                    and recorded["status"] == int(calculated["done"]), f"{key} step {calculated['step']}")
            checked += 1
    result = dict(ok=True, series=len(theory), steps=checked)
    print(result)
    save("checked.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", action="store_true")
    action.add_argument("--verify", action="store_true")
    if parser.parse_args().run:
        run()
    else:
        check_overlap()
