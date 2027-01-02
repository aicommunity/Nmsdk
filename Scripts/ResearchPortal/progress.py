"""Check the development ledger, its evidence, Git history and submodule pins.

A valid ledger can still have outstanding work. Use --require for a release gate.
Only the development tooling uses Python. No part of this runs in NeuroModeler.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "Docs" / "ResearchPortal"
STATES = {"planned", "running", "review", "passed", "failed", "skipped", "missing", "blocked"}
SHA = re.compile("[0-9a-f]{40}")


# Changes to the approved checks and dependencies require an explicit review.
# Each stage uses contiguous check numbers starting at 01.
SCOPE = {
    "01": (4, []),
    "02": (4, ["01"]),
    "03": (3, ["01"]),
    "04": (3, ["02", "03"]),
    "05": (3, ["03", "04"]),
    "06": (3, ["05"]),
    "07": (3, ["06"]),
    "08": (3, ["07"]),
    "09": (3, ["08"]),
    "10": (3, ["09"]),
    "11": (3, ["02", "09"]),
    "12": (3, ["09", "10"]),
    "13": (3, ["09", "10"]),
    "14": (3, ["10", "11", "12", "13"]),
    "15": (4, ["14"]),
    "16": (2, ["15"]),
    "17": (2, ["16"]),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True,
                                   encoding="utf-8").strip()


def verify_merge(repo, result, target, source):
    for ref in (result, target, source):
        require(SHA.fullmatch(ref), f"expected full commit id: {ref}")
    parents = git(repo, "show", "-s", "--format=%P", result).split()
    require(parents == [target, source], f"{repo}: wrong merge parents {parents}")


def verify_sources(root, baseline, *, initial=False):
    """Match the immutable baseline and the checked-out root tree independently."""
    repos = baseline["repositories"]
    require(baseline["schema"] == 1 and baseline["base"] == "develop2", "baseline version")
    require(repos and repos[0]["path"] == ".", "root missing")
    names = {r["path"] for r in repos}
    require(len(names) == len(repos), "duplicate repository")
    for item in repos:
        require(all(SHA.fullmatch(item[k]) for k in ("base", "master")), "invalid Git id")
    base = repos[0]["base"]
    def links(commit):
        rows = git(root, "ls-tree", "-r", commit).splitlines()
        return {row.split("\t")[1]: row.split()[2] for row in rows
                if row.startswith("160000 commit ")}
    saved = links(base)
    require(saved == {r["path"]: r["base"] for r in repos[1:]}, "baseline pins changed")
    current = links("HEAD")
    require(set(current) == set(saved), "new or missing submodule")
    for item in repos:
        path = item["path"]
        repo = root / path
        require(Path(git(repo, "rev-parse", "--show-toplevel")).resolve() == repo.resolve(),
                f"{path}: not a checkout")
        head = git(repo, "rev-parse", "HEAD")
        if path != ".":
            require(head == current[path], f"{path}: working copy differs from gitlink")
        if initial:
            require(head == item["base"], f"{path}: no longer at baseline")
            if item["active"]:
                require(git(repo, "branch", "--show-current") == baseline["branch"],
                        f"{path}: unexpected integration branch")
        require(git(repo, "merge-base", item["base"], head) == item["base"],
                f"{path}: develop2 baseline is not an ancestor")
        print(f"{path} {head}")


# Only these explicitly deferred items are outside the develop2 delivery.
# A generic skipped check must still block its stage.
DEFERRED = {"12.03", "15.04", "17.01", "17.02"}


def deferred(check):
    return check["id"] in DEFERRED and check["status"] == "skipped" and check.get("scope") == "outside-develop2"


def validate(plan, doc=DOC):
    require(plan["schema"] == 1, "unknown ledger format")
    stages = plan["stages"]
    index = {s["id"]: s for s in stages}
    require(len(stages) == len(index), "duplicate stage")
    require(set(index) == {f"{i:02}" for i in range(1, 18)}, "missing or extra stage")
    visiting, done, checks = set(), set(), set()

    def visit(sid):
        require(sid in index, f"unknown stage: {sid}")
        require(sid not in visiting, f"dependency cycle: {sid}")
        if sid in done:
            return
        visiting.add(sid)
        stage = index[sid]
        deps = stage["requires"]
        require(isinstance(deps, list) and len(set(deps)) == len(deps), f"bad dependencies: {sid}")
        for dep in deps:
            visit(dep)
        require(all(stage[key].strip() for key in ("owner", "title", "acceptance"))
                and stage["checks"], f"empty stage: {sid}")
        for check in stage["checks"]:
            key, status = check["id"], check["status"]
            require(re.fullmatch(sid + r"\.\d{2}", key) and key not in checks,
                    f"invalid or duplicate check: {key}")
            checks.add(key)
            require(status in STATES and check["name"].strip(), f"bad check: {key}")
            if status in {"failed", "skipped", "missing", "blocked"}:
                require(check.get("reason", "").strip(), f"{key}: explain the gap")
            if status in {"review", "passed", "failed"}:
                evidence = check["evidence"]
                file = (doc / evidence["file"]).resolve()
                require(file.is_relative_to(doc.resolve()) and file.is_file(),
                        f"{key}: missing evidence")
                # Normalize line endings for checkouts on both platforms.
                content = file.read_bytes().replace(b"\r\n", b"\n")
                require(content.strip() and hashlib.sha256(content).hexdigest() == evidence["sha256"],
                        f"{key}: empty or changed evidence")
                result = json.loads(content)
                require(result["status"] == status and key in result["checks"]
                        and isinstance(result["checks"], list), f"{key}: evidence status or scope")
                require(SHA.fullmatch(evidence["revision"]) and result["revision"] == evidence["revision"],
                        f"{key}: wrong revision")
                report_path = (doc / result["report"]).resolve()
                require(report_path.is_relative_to(doc.resolve()) and report_path.is_file(),
                        f"{key}: missing report")
                notes = report_path.read_bytes().replace(b"\r\n", b"\n")
                require(notes.strip() and hashlib.sha256(notes).hexdigest() == result["report_sha256"],
                        f"{key}: changed report")
                attachments = result.get("attachments", {})
                require(isinstance(attachments, dict), f"{key}: bad attachments")
                for name, digest in attachments.items():
                    path = (doc / name).resolve()
                    require(path.is_relative_to(doc.resolve()) and path.is_file(), f"{key}: missing attachment")
                    payload = path.read_bytes().replace(b"\r\n", b"\n")
                    require(payload.strip() and hashlib.sha256(payload).hexdigest() == digest,
                            f"{key}: changed attachment {name}")
        require(type(stage.get("accepted", False)) is bool, f"invalid acceptance: {sid}")
        if stage.get("accepted"):
            require(sid != "17" or not any(deferred(c) for c in stage["checks"]), "master excluded")
            require(all(c["status"] == "passed" or deferred(c) for c in stage["checks"]),
                    f"{sid}: mandatory checks outstanding")
            require(all(index[d].get("accepted") for d in deps), f"{sid}: dependency outstanding")
        visiting.remove(sid)
        done.add(sid)

    for sid in index:
        visit(sid)
    for sid, (count, dependencies) in SCOPE.items():
        required = {f"{sid}.{number:02}" for number in range(1, count + 1)}
        require({c["id"] for c in index[sid]["checks"]} == required,
                f"{sid}: mandatory check list changed")
        require(set(index[sid]["requires"]) == set(dependencies),
                f"{sid}: approved dependencies changed")
    return index

def report(index):
    for sid, stage in index.items():
        active = [c for c in stage["checks"] if not deferred(c)]
        if not active:
            print(f"{sid} outside develop2")
            continue
        pending = [c for c in active if c["status"] != "passed"]
        state = "accepted" if stage.get("accepted") else "open"
        print(f"{sid} {state:8} {len(active) - len(pending)}/{len(active)}"
              f" {stage['title']}")
        for c in pending:
            print(f"  {c['id']} {c['status']} {c['name']}", c.get("reason", ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", action="store_true", help="compare Git submodules with HEAD")
    parser.add_argument("--initial", action="store_true", help="also check exact original branch tips")
    parser.add_argument("--require", metavar="STAGE", help="fail unless the stage has been accepted")
    parser.add_argument("--merge", nargs=3, metavar=("RESULT", "TARGET_BEFORE", "SOURCE"))
    parser.add_argument("--repo", type=Path, default=ROOT, help="repository for --merge")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    try:
        index = validate(json.loads((DOC / "plan.json").read_text(encoding="utf-8")))
        if not args.quiet:
            report(index)
        if args.initial or args.sources:
            verify_sources(ROOT, json.loads((DOC / "baseline.json").read_text(encoding="utf-8")),
                           initial=args.initial)
        if args.merge:
            verify_merge(args.repo, *args.merge)
        if args.require is not None:
            require(args.require in index and index[args.require].get("accepted"),
                    f"stage {args.require} not accepted")
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
