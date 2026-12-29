"""Verify U05.06 on user-X99 from U05-06: python3 tools/verify.py work/series06."""
import json
from pathlib import Path
import re
import sys

from settings import configure

configure()
import audit
import growth
import measure
from audit import require


BASELINE = Path("../U05-05/work/series05")
HISTORICAL = ("D", "R12", "R16")
LABEL = re.compile(r"((?:f_|k_)?(?:refP|refN|corner|shiftP))([1-4])(_[mp]{2})?")
stem_audit = audit.audit
stem_growth = growth.check


def historical_label(name):
    """Only indexed targets moved. edge1..4 and drop1..6 have unchanged names."""
    m = LABEL.fullmatch(name)
    if m is None:
        return name
    return m[1]+str(int(m[2])+8)+(m[3] or "")


def compare_legacy(folder, row):
    """Compare native levels, complete outputs and potentials, including both rules."""
    code = folder.name[:-2]
    i = int(folder.name[-2:])
    source = BASELINE/f"{code}{i+8:02d}"
    for file in ("paths.tsv", "design.txt", "threshold.tsv"):
        require((source/file).read_bytes() == (folder/file).read_bytes(),
                f"{folder.name} {file} differs from {source.name}")
    events, tests = audit.stimuli(i)
    names = set(events)
    for prefix, admitted in zip(audit.PREFIX, row["admitted"]):
        if admitted:
            names.update(prefix+n for n in tests)
    mapping = {name: historical_label(name) for name in names}
    require(len(set(mapping.values())) == len(names), "non-unique historical label")
    current = audit.read_traces(folder/"trace.tsv", names)
    previous = audit.read_traces(source/"trace.tsv", set(mapping.values()))
    for label, old in mapping.items():
        require(current[label].tobytes() == previous[old].tobytes(),
                f"{folder.name} {label} differs from {source.name} {old}")
    old_own = mapping[f"refP{i}"]
    cold = audit.read_traces(source/"cold.tsv", {old_own}, header=False)
    require(cold[old_own].tobytes() == current[f"refP{i}"].tobytes(),
            f"{folder.name} cold replay differs from {source.name}")
    row.update(matched_U05_05=source.name, legacy_subthreshold=len(events),
               legacy_firing=len(names)-len(events))


def audit_one(folder):
    # This series replaces the old U05.04 subset with a U05.05 comparison.
    # Scope the replacement to the worker, including under multiprocessing spawn.
    old = audit.check_old
    try:
        audit.check_old = lambda *_: (0, 0)
        key, row = stem_audit(folder)
    finally:
        audit.check_old = old
    if row["panel"] == "old" and key[:-2] in HISTORICAL:
        compare_legacy(folder, row)
    return key, row


def compare_to_direct(models, partial):
    """Only relay lengths may differ from D. The fixed threshold must come from D."""
    missing = []
    for key, row in models.items():
        reference = models.get("D"+key[-2:])
        if reference is None:
            require(partial, f"{key} direct control missing")
            missing.append(key)
            continue
        require(row["bounds"][0] == reference["bounds"][3], f"{key} fixed threshold")
        for p, q in zip(row["paths"], reference["paths"], strict=True):
            require(p[:4] == q[:4], f"{key} changed address, lag, dendrite or contacts")
    return missing


class ProbeFolder:
    """Stem growth reserves indices 01..08 for a hard-coded U05.04 comparison.

    Offset both the index and its cycle table by two panels for this call only.
    All files are opened from the actual folder. Old U05.05 controls are
    checked separately by compare_legacy. Returned model IDs are unchanged.
    """
    def __init__(self, path):
        self.path = path
        self.name = f"D{int(path.name[-2:])+8:02d}"

    def __truediv__(self, name):
        return self.path/name


def growth_one(folder):
    cycles = growth.CYCLES
    try:
        growth.CYCLES = (None, None)+cycles
        return stem_growth(ProbeFolder(folder))
    except Exception as exc:
        raise ValueError(f"{folder.name}: {exc}") from exc
    finally:
        growth.CYCLES = cycles


def main(root):
    # audit.main handles the same command line and refuses to overwrite a result.
    partial = "--partial" in sys.argv
    if not partial:
        for name in ("audit.json", "growth.json", "summary.json", "verification.json"):
            require(not (root/name).exists(), f"{name} already exists")
    audit.audit = audit_one
    audit.compare_to_direct = compare_to_direct
    audit.main()
    if partial:
        return
    growth.check = growth_one
    growth.main(root)
    measure.main(root)
    checked = json.loads((root/"audit.json").read_text())
    probes = json.loads((root/"growth.json").read_text())
    native = json.loads((root/"summary.json").read_text())
    require(checked["ok"] and not checked["partial"] and not checked["unchecked_direct"]
            and set(checked["models"]) == set(audit.IDS) and checked["checked_models"] == 84,
            "incomplete native audit")
    require(native["ok"] and native["first_checked"] == checked["first_checked"],
            "firing coverage")
    require(set(probes["models"]) == set(growth.IDS) and len(growth.IDS) == 12,
            "direct growth coverage")
    for key, m in probes["models"].items():
        require(m["paths"] == checked["models"][key]["paths"], f"{key} probe history vs design")
    legacy = {key: m["matched_U05_05"] for key, m in checked["models"].items()
              if "matched_U05_05" in m}
    expected = {f"{code}{i:02d}": f"{code}{i+8:02d}" for code in HISTORICAL for i in range(1, 5)}
    require(legacy == expected, "U05.05 coverage")
    totals = {k: checked[k] for k in ("checked_models", "checked_trials", "checked_ticks",
                                       "stem_traces", "cold_checked", "first_checked", "silent",
                                       "legacy_subthreshold", "legacy_firing", "max_abs_error", "counts")}
    totals.update(ok=True, matched_U05_05=legacy, combined_checked=native["combined_checked"],
                  direct_probes=probes["probes"], max_probe_error=probes["max_error"])
    with (root/"verification.json").open("x", encoding="utf-8") as f:
        json.dump(totals, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
