"""Record task branch tips and audit paired feature merges and submodule transitions."""
import argparse
import json
from pathlib import Path

from progress import ROOT, SHA, git, require
from sync_feature import BASE, BASELINE, BRANCH, targets


def history(repo, base, tip, recorded=None):
    """The task may start earlier on the integration line than its eventual first parent."""
    span = f"{base}..{tip}"
    graph = {}
    for line in git(repo, "rev-list", "--parents", span).splitlines():
        commit, *parents = line.split()
        graph[commit] = parents
    names = {}
    if recorded is None:
        for line in git(repo, "for-each-ref", "--format=%(objectname) %(refname)", "refs/heads/task/").splitlines():
            commit, ref = line.split()
            names.setdefault(commit, []).append(ref.removeprefix("refs/heads/"))
    else:
        for row in recorded:
            names.setdefault(row["source"], []).append(row["task"])
    merges = []
    previous = base
    integrated = {base}
    seen = set()
    for commit in git(repo, "rev-list", "--reverse", "--first-parent", span).splitlines():
        parents = graph[commit]
        require(len(parents) == 2 and parents[0] == previous, f"{repo}: unexpected parents for {commit}")
        source = parents[1]
        labels = names.get(source, [])
        require(len(labels) == 1 and labels[0].startswith("task/"), f"{repo}: missing or ambiguous task for {source}")
        cursor = source
        count = 0
        while cursor not in integrated:
            require(cursor not in seen and len(graph.get(cursor, [])) == 1,
                    f"{repo}: unexpected task ancestry for {commit}")
            seen.add(cursor)
            cursor = graph[cursor][0]
            count += 1
        require(count, f"{repo}: no new task changes in {commit}")
        merges.append(dict(task=labels[0], start=cursor, target=previous, source=source,
                           result=commit, commits=count))
        integrated.add(commit)
        previous = commit
    require(previous == tip and set(graph) == seen | (integrated - {base}), f"{repo}: incomplete history")
    return merges


def transitions(root, base, tip, pins, histories):
    """Read each first-parent tree delta. A compatible final tree cannot excuse an earlier bad pin."""
    rows = git(root, "log", "--first-parent", "--reverse", "--raw", "--no-abbrev", "--no-renames",
               "--diff-merges=first-parent", "--format=@%H", f"{base}..{tip}").splitlines()
    current = dict(pins)
    expected = {p: [row["result"] for row in histories.get(p, [])] for p in pins}
    changes = {}
    order = []
    for line in rows:
        if line.startswith("@"):
            commit = line[1:]
            order.append(commit)
        elif line.startswith(":"):
            header, path = line[1:].split("\t", 1)
            old, new, before, after, action = header.split()
            if "160000" not in (old, new):
                continue
            require(old == new == "160000" and action == "M" and current.get(path) == before,
                    f"{commit}: unexpected gitlink {path}")
            require(expected[path] and expected[path].pop(0) == after, f"{commit}: out-of-order pin for {path}")
            changes.setdefault(commit, {})[path] = after
            current[path] = after
    require(order == [r["result"] for r in histories["."]] and not any(expected.values()),
            "incomplete gitlink history")
    actual = {s.split("\t")[1]: s.split()[2] for s in git(root, "ls-tree", "-r", tip).splitlines()
              if s.startswith("160000 commit ")}
    require(current == actual, "final gitlinks differ")
    return changes


def audit(root, recorded=None):
    tips = targets(root) if recorded is None else recorded["tips"]
    require(all(SHA.fullmatch(tip) for tip in tips.values()), "invalid revision")
    manifest = json.loads(git(root, "show", f"{tips['.']}:{BASELINE}"))
    bases = {r["path"]: r["base"] for r in manifest["repositories"]}
    active = {r["path"] for r in manifest["repositories"] if r["active"]}
    require(bases["."] == BASE and len(bases) == 8 and set(tips) == active and manifest["branch"] == BRANCH,
            "wrong repository set")
    pins = {k: v for k, v in bases.items() if k != "."}
    histories = {}
    for path in sorted(tips):
        saved = None if recorded is None else recorded["merges"][path]
        histories[path] = history(root / path, bases[path], tips[path], saved)
    changes = transitions(root, BASE, tips["."], pins, histories)
    result = dict(branch=BRANCH, tips=tips, bases=bases, merges=histories, gitlinks=changes)
    require(recorded is None or recorded == result, "record differs from Git history")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--save", type=Path, help="create a new ledger from local feature and task refs")
    mode.add_argument("--verify", type=Path, help="verify recorded commits without local task refs")
    args = parser.parse_args()
    record = audit(ROOT, json.loads(args.verify.read_bytes()) if args.verify else None)
    if args.save:
        with args.save.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(record, out, ensure_ascii=False, indent=2, sort_keys=True)
            out.write("\n")
    for path, rows in record["merges"].items():
        print(path, len(rows), "merges,", sum(r["start"] != r["target"] for r in rows), "parallel")
    print(sum(map(len, record["gitlinks"].values())), "gitlink updates", record["tips"]["."])
