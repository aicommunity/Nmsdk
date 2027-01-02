"""After progress.py --sources, compare the integration branch with origin.

Exit 0 when synchronized, 2 when a fast-forward is pending, 1 on error.
Only --push writes. Rerun after partial delivery, without rolling any repository back.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from progress import ROOT, SHA, git, require


BRANCH = "feature/neuromodeler-research-portal"
REF = "refs/heads/" + BRANCH
BASE = "82e3b681dfa4e1d2bab7af6d856df8d33d6b8011"
BASELINE = "Docs/ResearchPortal/baseline.json"


def tip(repo):
    folder, commit = git(repo, "rev-parse", "--show-toplevel", "--verify", REF + "^{commit}").splitlines()
    require(Path(folder).resolve() == repo.resolve() and SHA.fullmatch(commit), f"{repo}: missing checkout")
    return commit


def targets(root):
    """Resolve immutable source IDs, even when a task branch is checked out."""
    commit = tip(root)
    baseline = json.loads(git(root, "show", f"{commit}:{BASELINE}"))
    repos = baseline["repositories"]
    require(baseline["schema"] == 1 and baseline["base"] == "develop2" and baseline["branch"] == BRANCH
            and repos and repos[0]["path"] == "." and repos[0]["base"] == BASE, "unexpected baseline")
    active = {r["path"] for r in repos if r["active"] is True}
    require({".", "Bin", "Rdk", "Libraries/Nmsdk-PulseLib"} <= active and
            all(type(r["active"]) is bool for r in repos), "missing active repository")

    def pins(rev):
        return {line.split("\t")[1]: line.split()[2] for line in git(root, "ls-tree", "-r", rev).splitlines()
                if line.startswith("160000 commit ")}

    original, current = pins(BASE), pins(commit)
    require(len(original) == len(repos)-1 and original == {r["path"]: r["base"] for r in repos[1:]}
            and original.keys() == current.keys(), "unexpected submodule pins")
    result = {}
    for path, base in original.items():
        if path in active:
            require(tip(root / path) == current[path], f"{path}: feature tip differs from Nmsdk gitlink")
            result[path] = current[path]
        else:
            require(current[path] == base, f"{path}: inactive gitlink changed")
    result["."] = commit  # Publish Nmsdk last.
    for path, target in result.items():
        base = original.get(path, BASE)
        require(git(root / path, "merge-base", base, target) == base, f"{path}: unrelated to develop2")
    return result


def remote(repo):
    lines = git(repo, "ls-remote", "--refs", "origin", REF).split()
    require(len(lines) == 2 and lines[1] == REF and SHA.fullmatch(lines[0]),
            f"{repo}: missing or ambiguous origin branch")
    return lines[0]


def sync(root, push=False):
    desired = targets(root)
    pending = {}
    for path, target in desired.items():
        repo = root / path
        url = git(repo, "remote", "get-url", "--all", "origin")
        require(url and "\n" not in url and url == git(repo, "remote", "get-url", "--push", "--all", "origin"),
                f"{path}: require one matching origin for checking and pushing")
        old = remote(repo)
        print(f"{path} origin={old} feature={target}")
        if old != target:
            require(git(repo, "merge-base", old, target) == old, f"{path}: origin ahead or divergent")
            pending[path] = old
    if not pending or not push:
        return 2 if pending else 0

    def send(path, *options):
        git(root / path, "push", "--porcelain", "--no-follow-tags", "--recurse-submodules=no",
            *options, "origin", f"{desired[path]}:{REF}")

    def publish(path):
        require(tip(root / path) == desired[path], f"{path}: local branch changed during verification")
        require(remote(root / path) == pending[path], f"{path}: origin moved during verification")
        send(path)

    for path in pending:
        send(path, "--dry-run")
    for path in pending:
        if path != ".":
            publish(path)
    # Check every pin on origin after the submodule writes, even unchanged ones.
    for path, target in desired.items():
        repo = root / path
        if path == "." and path in pending:
            publish(path)
        else:
            require(tip(repo) == target, f"{path}: local branch changed during verification")
        require(remote(repo) == target, f"{path}: origin verification failed")
        print(f"{path} verified={target}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--push", action="store_true", help=f"fast-forward only {BRANCH} on origin")
    args = parser.parse_args()
    try:
        return sync(ROOT, args.push)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
