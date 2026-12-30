"""Verify U05.09 from U05-09 on user-X99: python3 tools/verify.py work/series09."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys

from settings import GAINS, IDS, PANELS, PRIOR, REUSED, configure

configure()
import audit
import growth
import measure
from audit import require


stem_audit = audit.audit


def files_for(key):
    extra = ("growth.tsv", "probes.tsv", "reference.tsv") if key.startswith("D") else (
        "iterations.tsv", "steps.tsv")
    if key.startswith(("Q", "W")):
        extra += ("signals.tsv",)
    if key.startswith("W"):
        extra += ("memory.tsv",)
    return audit.FILES + extra


@lru_cache(maxsize=1)
def prior_manifest():
    """Compare the transferred data to both the U05.08 files and their recorded hashes."""
    manifest = PRIOR.with_suffix(".sha256")
    rows = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        require(len(digest) == 64 and name not in rows, f"{manifest} duplicate or malformed {name}")
        rows[name] = digest
    return rows


def compare_file(folder, file):
    rel = f"{folder.name}/{file}"
    digest = hashlib.sha256()
    with (PRIOR/rel).open("rb") as old, (folder/file).open("rb") as new:
        while True:
            block = old.read(1024*1024)
            require(block == new.read(1024*1024), f"{rel} changed relative to U05.08")
            if not block:
                break
            digest.update(block)
    require(prior_manifest().get(rel) == digest.hexdigest(), f"{rel} U05.08 manifest mismatch")


def check_direct_subset(folder, i, stored, data, events, tests):
    """Stem calls this hook only on D01..08. The outer audit covers all 60 reused IDs."""
    require(folder.name == f"D{i:02d}" and folder.name in REUSED, "unexpected legacy subset")
    require(stored == audit.calibration(PRIOR/folder.name/"threshold.tsv"), "old D threshold")
    return len(events), len(data)-len(events)


def audit_one(folder):
    key = folder.name
    require(key in IDS, f"{key} unknown model")
    require(not (folder/"refused.txt").exists(), f"{key} iterative refusal, incomplete model")
    files = files_for(key)
    for file in files:
        path = folder/file
        require(path.is_file() and path.stat().st_size > 0, f"{path} missing or empty")
        if key in REUSED:
            compare_file(folder, file)
    name, row = stem_audit(folder)
    i = int(key[-2:])
    require(name == key and row["panel"] == tuple(PANELS)[(i-1)//4], f"{key} panel mismatch")
    require(row["checked_trials"] == 38 and row["checked_ticks"] == 38*audit.N and
            row["cold_checked"] == 1 and len(row["first"]) == 29 and
            row["first_checked"] == 29*sum(row["admitted"]), f"{key} trial coverage")
    row.update(reused=key in REUSED, matched_files=0)
    if key in REUSED:
        row.update(matched_U05_08=key, matched_files=len(files),
                   legacy_subthreshold=row["checked_trials"], legacy_firing=row["first_checked"])
    return name, row


# Install in this entry point and any workers started under multiprocessing spawn.
audit.check_old = check_direct_subset
audit.audit = audit_one


def main(root):
    # Stem's CLI supports --partial [--models D01 Q1201 ...] and --workers 1..4.
    # Partial checks write partial.json only, with the missing IDs and unchecked controls.
    partial = "--partial" in sys.argv
    if not partial:
        for name in ("audit.json", "growth.json", "summary.json", "verification.json"):
            require(not (root/name).exists(), f"{name} already exists")
    audit.main()
    if partial:
        return
    checked = json.loads((root/"audit.json").read_text())
    models = checked["models"]
    require(checked["ok"] and not checked["partial"] and not checked["unchecked_direct"]
            and not checked["missing"] and set(models) == set(IDS)
            and len(models) == checked["checked_models"] == 140, "native audit coverage")
    legacy = {key: m["matched_U05_08"] for key, m in models.items() if m["reused"]}
    matched_files = sum(m["matched_files"] for m in models.values())
    require(legacy == {k: k for k in REUSED} and len(legacy) == 60 and matched_files == 480,
            "incomplete U05.08 controls")
    require(checked["legacy_subthreshold"] == 60*38 and
            checked["legacy_firing"] == sum(models[k]["first_checked"] for k in REUSED),
            "legacy trial totals")
    growth.main(root)
    measure.main(root)
    probes = json.loads((root/"growth.json").read_text())
    native = json.loads((root/"summary.json").read_text())
    require(set(probes["models"]) == set(growth.IDS) and len(growth.IDS) == 28,
            "direct growth coverage")
    for key, m in probes["models"].items():
        require(m["paths"] == models[key]["paths"], f"{key} probe history vs design")
    require(native["ok"] and native["first_checked"] == checked["first_checked"]
            and set(native["groups"]) == set(GAINS), "aggregate coverage")
    combined = 0
    for code, panels in native["groups"].items():
        require(set(panels) == set(PANELS), f"{code} panel coverage")
        for panel, rules in panels.items():
            start = PANELS[panel][0]
            members = [models[f"{code}{i:02d}"] for i in range(start, start+4)]
            require([r["rule"] for r in rules] == list(audit.RULES), f"{code} {panel} rule order")
            for idx, row in enumerate(rules):
                admitted = sum(m["admitted"][idx] for m in members)
                expected = 28 if admitted else 0
                require(row["admitted"] == admitted and row["refused"] == 4-admitted and
                        row["all_trials"]["evaluated"] == 29*admitted and
                        row["combined_all"]["evaluated"] == len(row["combined"]) == expected,
                        f"{code} {panel} {row['rule']} incomplete OR")
                combined += expected
    require(native["combined_checked"] == combined, "OR total")
    totals = {k: checked[k] for k in ("checked_models", "checked_trials", "checked_ticks",
                                       "stem_traces", "cold_checked", "first_checked", "silent",
                                       "legacy_subthreshold", "legacy_firing", "max_abs_error", "counts")}
    totals.update(ok=True, matched_U05_08=legacy, matched_files=matched_files,
                  reused_models=len(legacy), new_models=len(models)-len(legacy),
                  combined_checked=combined, direct_probes=probes["probes"],
                  max_probe_error=probes["max_error"])
    with (root/"verification.json").open("x", encoding="utf-8") as f:
        json.dump(totals, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
