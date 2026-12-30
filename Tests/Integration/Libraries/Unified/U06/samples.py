"""One source schedule per size. Duplicates and perturbations never split a family."""
from pathlib import Path
import hashlib
import random
import json
import secrets
import sys

GROUPS = {"dev": 4, "tune": 8, "part01": 160, "part02": 160, "part03": 160, "part04": 160}
TAGS = ("four", "six", "many", "eight")
# (old address sequence, substituting addresses, wrong address)
OLD = {"four": [12, 73, 105, 181], "six": [12, 73, 105, 181, 232, 314],
       "many": [12, 73, 12, 73, 12, 73], "eight": [12, 73, 105, 181, 12, 73, 105, 181]}


def generate(root, seed):
    root.mkdir()
    rng = random.Random(seed)
    used = set()
    (root/"seed.txt").write_text(str(seed)+"\n")
    for group, n in GROUPS.items():
        with (root/(group+".jsonl")).open("x") as f:
            for i in range(n):
                family = {}
                for size in (4, 6, 8):
                    while True:
                        t = [rng.randint(34, 62)]
                        for j in range(1, size):
                            t.append(t[-1]+rng.randint(66, 81 if size == 8 else 90))
                        signature = tuple(x-t[0] for x in t)
                        if signature not in used:
                            break
                    used.add(signature)
                    family[str(size)] = t
                print(json.dumps(family), file=f)
    print("relative schedules", len(used))
    for f in sorted(root.glob("*")):
        print(hashlib.sha256(f.read_bytes()).hexdigest(), f)


def examples(group):
    rows = Path("protocol/data/"+group+".jsonl").read_text().splitlines()
    assert len(rows) == GROUPS[group]
    for i, line in enumerate(rows, 1):
        for tag in TAGS:
            yield i, tag, json.loads(line)[str(len(OLD[tag]))]


def demonstration(tag, times):
    return list(zip(OLD[tag], times, strict=True))


def encode(old, events):
    result = {a: [] for a in sorted(set(a for a, _ in old) | {401, 527, 603})}
    for a, t in sorted(events):
        assert 0 < t < 780
        result[a].append(t)
    for ts in result.values():
        assert all(y-x > 20 for x, y in zip(ts, ts[1:]))
    return result


def trials(old, b=401, veto=False, second=False):
    """The first substitution targets event 1. The second targets event n-2."""
    n = len(old)
    a = 1
    q = old[:a]+old[a+1:]
    added = (b, old[a][1])
    teach = {"old": (old, True), "quiet": ([], False)}
    for j in range(n):
        teach[f"omit{j:02}"] = (old[:j]+old[j+1:], False)
    start = list(teach)
    teach.update(new=(q+[added], not veto), both=(old+[added], not veto))
    if second:
        j = n-2
        hide = old[:j]+old[j+1:]
        teach["next"] = (hide+[(527, old[j][1])], True)
        teach["joint"] = (old+[(527, old[j][1])], True)
    jitter = (3, -4, 2, -2, 4, 1, -3, 5)
    mixed = [(addr, t+jitter[i]) for i, (addr, t) in enumerate(old)]
    h = mixed[:a]+mixed[a+1:]
    repl = b, mixed[a][1]
    test = {"old": (mixed, True), "absent": (h, False),
            "oldlate": (h+[(old[a][0], mixed[a][1]+40)], False),
            "oldshift": ([(addr, t+37) for addr, t in old], True),
            "new": (h+[repl], not veto), "both": (mixed+[repl], not veto),
            "wrong": (h+[(603, mixed[a][1])], False),
            "late": (h+[(b, mixed[a][1]+40)], False),
            "early": (h+[(b, mixed[a][1]-36)], False),
            "alone": ([repl], False)}
    if second:
        j = n-2
        hide = mixed[:j]+mixed[j+1:]
        test["next"] = (hide+[(527, mixed[j][1])], True)
        test["joint"] = (mixed+[(527, mixed[j][1])], True)
        test["nextlate"] = (hide+[(527, mixed[j][1]+40)], False)
        test["nextnone"] = (hide, False)
    def pack(rows):
        return {k: (encode(old, x), label) for k, (x, label) in rows.items()}
    train, check = pack(teach), pack(test)
    assert all(v[0] != w[0] for v in check.values() for w in train.values())
    return {k: train[k] for k in start}, train, check


if __name__ == "__main__":
    generate(Path("protocol/data"), int(sys.argv[1]) if len(sys.argv)>1 else secrets.randbits(256))
