"""Persist the per-pair first-crossing grid and verify its summaries on reload."""
import json
from pathlib import Path
import sys
import numpy as np
from sweep import (BASE, OWN, SILENT, crossings, panel, read_paths, read_thresholds, require)


def main(root):
    pairs, distance, by_own, probes = panel()
    report = json.loads((root/"sweep.json").read_text())
    values = dict(pairs=pairs, distance=distance, source_index_and_distance=by_own,
                  original=np.array(OWN), silent=SILENT, rules=np.array(["K0","K1"]))
    for code in "IFDSRAH":
        for i in range(4):
            name = f"{code}{i+1:02d}"
            paths = read_paths(BASE/name/"paths.tsv")
            th = read_thresholds(root/name/"threshold.tsv")
            ticks, _, _ = crossings(paths, pairs, th, probes[i])
            values[name] = ticks.astype(np.int16)
            values["admit_"+name] = th < 1
    with (root/"grid.npz").open("xb") as file:
        np.savez_compressed(file, **values)
    profiles = {}
    with np.load(root/"grid.npz", allow_pickle=False) as data:
        require(set(data.files)==set(values) and
                all(np.array_equal(v, data[k]) for k,v in values.items()), "grid readback")
        for code in "IFDSRAH":
            models = [f"{code}{i:02d}" for i in range(1,5)]
            for k, result in enumerate(report["groups"][code]):
                hits = np.stack([data[m][k]<SILENT for m in models])
                admission = np.array([data["admit_"+m][k] for m in models])
                require(not hits[~admission].any(), "refusal output")
                own = np.take_along_axis(hits, by_own[:, :, 0], axis=1)
                require(int(own.sum())==(result["own"]["all"]["hit"] or 0), "own total")
                accepted = hits.any(axis=0)
                require(int(accepted.sum())==(result["combined"]["all"]["hit"] or 0), "union")
                if not admission.any():
                    continue
                bins = {}
                for d in np.unique(distance):
                    mask = distance==d
                    bins[int(d)] = [int(accepted[mask].sum()), int(mask.sum())]
                first_miss = min((d for d,(h,n) in bins.items() if h<n), default=None)
                last_hit = max((d for d,(h,n) in bins.items() if h), default=None)
                profiles[f"{code}{k}"] = dict(first_miss=first_miss, last_hit=last_hit,
                                              by_minimum_distance=bins)
                print(code, k, first_miss, last_hit)
    with (root/"distance.json").open("x") as f:
        json.dump(profiles, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
