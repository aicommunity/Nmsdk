"""Read-only origin checks for the two planned --no-ff handoffs. Never merge or update refs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from progress import ROOT, SHA, git, require, verify_merge
from sync_feature import BASE, BASELINE, BRANCH

SOURCES = {"develop2": BRANCH, "master": "develop2"}


def refs(repo, names):
    require(Path(git(repo, "rev-parse", "--show-toplevel")).resolve() == repo.resolve(),
            f"{repo}: missing checkout")
    wanted = {"refs/heads/" + n for n in names}
    rows = git(repo, "ls-remote", "--refs", "origin", *sorted(wanted)).splitlines()
    result = {}
    for row in rows:
        oid, ref = row.split()
        require(ref in wanted and SHA.fullmatch(oid), f"{repo}: unexpected origin ref")
        wanted.remove(ref)
        result[ref[len("refs/heads/"):]] = oid
    require(not wanted, f"{repo}: missing origin refs {sorted(wanted)}")
    return result


def pins(root, revision):
    return {line.split("\t")[1]: line.split()[2] for line in git(root, "ls-tree", "-r", revision).splitlines()
            if line.startswith("160000 commit ")}


def validate(root, record, repos):
    target = record["target"]
    source = SOURCES[target]
    tips = record["tips"]
    require(record.keys() == {"target", "tips"} and tips.keys() == repos.keys(), "wrong repository set")
    for path, active in repos.items():
        row = tips[path]
        names = {source, target} if active else {"develop2", "master"}
        require(row.keys() == names and all(SHA.fullmatch(v) for v in row.values()), f"{path}: wrong refs")
        if active:
            a, b = row[target], row[source]
            require(a != b and git(root / path, "merge-base", a, b) == a,
                    f"{path}: {target} already integrated or diverged, review required")
        else:
            require(row["master"] == row["develop2"], f"{path}: inactive module diverged")
    for name in (source, target):
        expected = {p: tips[p][name if active else "develop2"] for p, active in repos.items() if p != "."}
        require(pins(root, tips["."][name]) == expected, f"{name}: origin branches differ from Nmsdk pins")


def verify(root, before, after, repos):
    validate(root, before, repos)
    target = before["target"]
    source = SOURCES[target]
    require(after.keys() == before["tips"].keys(), "incomplete result")
    for path, active in repos.items():
        row = before["tips"][path]
        require(after[path].keys() == row.keys(), f"{path}: missing result ref")
        if not active:
            require(after[path] == row, f"{path}: inactive module changed")
            continue
        repo = root / path
        require(after[path][source] == row[source], f"{path}: source moved during handoff")
        result = after[path][target]
        verify_merge(repo, result, row[target], row[source])
        # No content changes are expected when the destination is already an ancestor.
        changed = git(repo, "diff", "--no-renames", "--name-only", row[source], result, "--").splitlines()
        expected = {p for p, flag in repos.items() if flag and p != "."} if path == "." else set()
        require(set(changed) == expected, f"{path}: unexpected merge delta {changed[:10]}")
    require(pins(root, after["."][target]) == {p: row[target] for p, row in after.items() if p != "."},
            "merged Nmsdk does not pin the exact submodule merges")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=SOURCES)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--save", type=Path, help="create a pre-merge origin record")
    mode.add_argument("--verify", type=Path, help="check the published merges against a pre-merge record")
    args = parser.parse_args()
    baseline = json.loads((ROOT / BASELINE).read_bytes())
    repos = {r["path"]: r["active"] for r in baseline["repositories"]}
    require(repos.keys() == {".", *pins(ROOT, BASE)} and
            {p for p, flag in repos.items() if flag} == {".", "Bin", "Libraries/Nmsdk-PulseLib", "Rdk"},
            "unexpected baseline")
    source = SOURCES[args.target]

    def read(path):
        return refs(ROOT / path, [source, args.target] if repos[path] else ["master", "develop2"])

    with ThreadPoolExecutor(max_workers=4) as pool:
        tips = dict(zip(repos, pool.map(read, repos)))
    if args.verify:
        before = json.loads(args.verify.read_bytes())
        require(before["target"] == args.target, "wrong target")
        verify(ROOT, before, tips, repos)
        print("Verified published merge parents, trees and gitlinks")
    else:
        record = dict(target=args.target, tips=tips)
        validate(ROOT, record, repos)
        if args.save:
            with args.save.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(record, out, sort_keys=True, indent=2)
                out.write("\n")
        print("Preflight only. No branches changed.")
    for path in repos:
        if repos[path]:
            print(path, source, tips[path][source], args.target, tips[path][args.target])


if __name__ == "__main__":
    main()
