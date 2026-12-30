"""Post-selection audit of effective novelty at the pulse synapses.

Run after maps13.py and compare.py. Use only frozen paths, thresholds and
records. A training match is equality of BOTH complete lists of rising
ticks at the outputs of the two active segments. The expanded set of
22 inputs of each of the four members of the group is used for all arms.
"""
from collections import Counter
import json
from itertools import product
from pathlib import Path
import numpy as np

from maps13 import ARMS, GAINS, PANELS, CORNERS, ADDRESSES, SCENARIOS, inputs, require
from prior_terminal import audit
from equations import TICKS

ROOT = Path("work/series13")
HELD = ("20", "02", "11")
KNOWN = ("00", "10", "01")


def edges(signal):
    change = np.diff(np.asarray(signal, dtype=np.int8), prepend=0)
    return tuple(map(int, np.flatnonzero(change > 0))), tuple(map(int, np.flatnonzero(change < 0)))


def split(raw):
    return edges(np.frombuffer(raw, dtype=np.int8))


def main():
    report = json.loads((ROOT/"maps13.json").read_text())
    require(report["ok"] and json.loads((ROOT/"compare.json").read_text())["ok"], "map checks")
    labels = {"center", "quiet", "lineA", "lineB", *(f"drop{i}" for i in range(1, 7)),
              *(p+c for p, c in product(KNOWN, CORNERS))}
    result = {}
    overlaps = 0
    witnesses = {}
    with np.load(ROOT/"grid13.npz", allow_pickle=False) as archive:
        for code, gain in GAINS.items():
            signals = {(j, d): inputs(a, d, gain) for j, a in enumerate(ADDRESSES)
                       for d in range(3)}
            rises = {key: [split(row)[0] for row in value] for key, value in signals.items()}
            same = {}
            for p in HELD:
                same[p] = np.zeros((459, 419), dtype=bool)
                for q in KNOWN:
                    line = [np.array([a == b for a, b in zip(rises[j, int(p[j])],
                             rises[j, int(q[j])], strict=True)]) for j in (0, 1)]
                    same[p] |= line[0][:, None] & line[1][None, :]
            total = {p: {a: Counter() for a in ARMS} for p in HELD}
            for panel, (start, _) in PANELS.items():
                training = set()
                pos = np.zeros((459, 419), dtype=bool)
                far = np.ones_like(pos)
                first = np.full((len(SCENARIOS), *pos.shape), TICKS, dtype=np.int16)
                for i in range(start, start+4):
                    key = f"T{code}{i:02d}"
                    x, y = audit.centers(i)[i]
                    u, v = x-41, y-81
                    pos[u-20:u+21, v-20:v+21] = True
                    far[max(0, u-59):u+60, max(0, v-59):v+60] = False
                    np.minimum(first, archive[key], out=first)
                    by_name = audit.read_traces(ROOT/key/"S00/train.tsv", labels, header=False)
                    for trace in by_name.values():
                        training.add((edges(trace[:, 2])[0], edges(trace[:, 3])[0]))
                    names = {a+p+c for a, p, c in product(ARMS, (*KNOWN, *HELD, "back"), CORNERS)}
                    controls = audit.read_traces(ROOT/key/"test.tsv", names, header=False)
                    for p, corner in product((*KNOWN, *HELD), CORNERS):
                        dx, dy = CORNERS[corner]
                        for j, n in enumerate((u+dx, v+dy)):
                            actual = signals[j, int(p[j])][n]
                            for a in ARMS:
                                raw = controls[a+p+corner][:, 2+j].astype(np.uint8).tobytes()
                                require(actual == raw, key+" direct transmission")
                                overlaps += 1
                            if key in ("T1611", "T1627") and corner == "mp" and j and p in ("00","01","02"):
                                witnesses.setdefault(key, {})[p] = split(actual)

                # Equality against all measured positive and negative training
                # records of this group, including possible matches at other x,y.
                for p in HELD:
                    matches = np.zeros_like(pos)
                    for left, right in training:
                        rows = [i for i, t in enumerate(rises[0, int(p[0])]) if t == left]
                        cols = [i for i, t in enumerate(rises[1, int(p[1])]) if t == right]
                        if rows and cols:
                            matches[np.ix_(rows, cols)] = True
                    for a in ARMS:
                        t = first[SCENARIOS.index((a, p))]
                        misses = pos & ((t < 520) | (t > 1020))
                        false = far & (t < TICKS)
                        row = report["groups"][code][panel][a][p]
                        require(int(misses.sum()) == row["misses"] and int(false.sum()) == row["far"],
                                key+" paired errors")
                        fresh = ~matches & ~same[p]
                        total[p][a].update(positive=int(pos.sum()), far_size=int(far.sum()),
                            matched_training=int((pos & matches).sum()),
                            same_at_xy=int((pos & same[p]).sum()),
                            unmatched=int((pos & ~matches).sum()),
                            unmatched_missed=int((misses & ~matches).sum()),
                            matched_missed=int((misses & matches).sum()),
                            unmatched_far=int((far & ~matches).sum()),
                            unmatched_false=int((false & ~matches).sum()),
                            fresh=int((pos & fresh).sum()), fresh_missed=int((misses & fresh).sum()),
                            fresh_far=int((far & fresh).sum()), fresh_false=int((false & fresh).sum()))
            result[code] = total
    require(overlaps == 56*6*4*2*3, "transmission overlap")
    with Path("work/transfer.json").open("x") as f:
        json.dump(dict(ok=True, overlaps=overlaps, witnesses=witnesses, totals=result),
                  f, indent=2)
        f.write("\n")
    print("verified", overlaps, "active output records")
    for g, totals in result.items():
        for p, arms in totals.items():
            r = arms["J"]
            print(g, p, r["matched_training"], r["same_at_xy"], r["fresh"],
                  *(arms[a]["fresh_missed"] for a in ARMS))


if __name__ == "__main__":
    main()
