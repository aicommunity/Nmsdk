"""Descriptive analysis on the already opened series. No new threshold is fitted."""
import json
import sys
from pathlib import Path
import numpy as np
from measure import GROUPS, IDS, NEG, POS, need
from equations import read_trials


def describe(folder, model):
    trials, _ = read_trials(folder / "trace.tsv")
    widths = []
    for waveform in trials["pulse"][:, 4:].T:
        above = np.flatnonzero(waveform >= waveform.max() / 2)
        need(len(above) and above[0] > 0 and above[-1] < len(waveform) - 1
             and np.all(np.diff(above) == 1), "half-height interval")
        widths.append(len(above))
    i = int(folder.name[1:])
    own, shift = f"refP{i}", f"shiftP{i}"
    peaks = model["peaks"]
    other = [k for k in POS if k != own]
    # First crossing in the required window for both presentations.
    high = min(peaks[k]["inside"] for k in (own, shift))
    low = max(model["low"], peaks[shift]["before"], peaks[shift]["after"])
    neg = max(low, *(peaks[k]["peak"] for k in NEG))
    all_wrong = max(neg, *(peaks[k]["peak"] for k in other))
    return dict(widths=widths, lower_negative=neg, lower_selective=all_wrong, upper=high,
                gap_negative=high-neg, gap_selective=high-all_wrong,
                false_responses=[k for k in NEG if model["outputs"][k]["count"]])


def main(root):
    data = json.loads((root / "summary.json").read_text())
    need(data["ok"] and not data["incomplete_groups"] and set(data["groups"]) == set(GROUPS),
         "full series required")
    growth = json.loads((root / "growth.json").read_text())
    need(len(growth["models"]) == 28 and set(growth["models"]) == set(data["models"]), "models")
    for i in IDS:
        for name in ("paths.tsv", "threshold.tsv", "trace.tsv", "cold.tsv"):
            need((root/f"S{i:02d}"/name).read_bytes() == (root/f"R{i:02d}"/name).read_bytes(),
                 f"S and R disagree on {name}")
    report = dict(phase="post hoc, first crossings only", same_S_R=True, groups={})
    for code in GROUPS:
        need(data["groups"][code]["admitted"] == 4, "refusals")
        rows = [describe(root/key, data["models"][key]) for key in (f"{code}{i:02d}" for i in IDS)]
        worst_neg = min(r["gap_negative"] for r in rows)
        worst_all = min(r["gap_selective"] for r in rows)
        common = min(r["upper"] for r in rows) - max(r["lower_selective"] for r in rows)
        report["groups"][code] = dict(models=rows, min_negative=worst_neg,
                                      min_selective=worst_all, common_selective=common)
        print(code, rows[0]["widths"], *(f"{v:.9g}" for v in (worst_neg, worst_all, common)),
              [",".join(k[-1] for k in r["false_responses"]) for r in rows])
    with (root/"description.json").open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
