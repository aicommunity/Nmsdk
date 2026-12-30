"""Generate all source families before running any held-out case."""
import hashlib
import json
from pathlib import Path
import random
import secrets
import sys
from samples import encode

SIZES = dict(dev=4, tune=8, part01=160, part02=160, part03=160, part04=160)
SHAPES = {"distinct04": (4, 4), "distinct06": (6, 6), "repeat06": (6, 2), "repeat08": (8, 4)}
PORTS = [12, 73, 105, 181, 232, 314, 336, 368]


def draw(seed):
    root = Path("protocol/data")
    root.mkdir()
    (root/"seed.txt").write_text(str(seed)+"\n")
    used = set()
    r = random.Random(seed)
    for group, count in SIZES.items():
        with (root/(group+".jsonl")).open("x") as f:
            for i in range(1, count+1):
                times, pos, noise = {}, {}, {}
                for n in (4, 6, 8):
                    while True:
                        t = [r.randint(34, 65)]
                        for j in range(1, n):
                            t.append(t[-1]+r.randint(72, 81 if n == 8 else 91))
                        relative = tuple(x-t[0] for x in t)
                        if relative not in used:
                            break
                    used.add(relative)
                    times[n], pos[n] = t, r.randrange(1, n-1)
                    noise[n] = [r.choice([-5, -4, -2, -1, 1, 2, 4, 5]) for j in t]
                family = {}
                for tag, (n, k) in SHAPES.items():
                    ports = r.sample(PORTS, k)
                    a = [ports[j % k] for j in range(n)]
                    other = r.choice([u for u in ports if u != a[pos[n]]])
                    blank, wrong = r.sample([401, 527, 603], 2)
                    family[tag] = dict(old=list(zip(a, times[n])), pos=pos[n], noise=noise[n],
                                       blank=blank, busy=other, wrong=wrong,
                                       order=r.sample(range(n), n), shift=r.choice([-24, 24]))
                print(json.dumps(family, separators=(",", ":")), file=f)
    print("relative source schedules", len(used))
    for f in sorted(root.glob("*")):
        print(hashlib.sha256(f.read_bytes()).hexdigest(), f)


def examples(group):
    items = Path(f"protocol/data/{group}.jsonl").read_text().splitlines()
    assert len(items) == SIZES[group]
    for i, line in enumerate(items, 1):
        for tag, task in json.loads(line).items():
            yield i, tag, task


def trials(task, source, redundant=False):
    old = [tuple(x) for x in task["old"]]
    j, b = task["pos"], task[source]
    assert b != old[j][0]
    q = old[:j]+old[j+1:]
    added = b, old[j][1]
    core = {"old": (old, True), "quiet": ([], False)}
    for k in range(len(old)):
        core[f"omit{k:02}"] = (old[:k]+old[k+1:], False)
    start = list(core)
    core["new"] = ((old if redundant else q)+[added], True)
    core["both"] = (old+[added], True)
    mixed = [(a, t+d) for (a, t), d in zip(old, task["noise"], strict=True)]
    absent = mixed[:j]+mixed[j+1:]
    t = mixed[j][1]
    repl = b, t
    held = {"old": (mixed, True), "absent": (absent, False),
            "oldlate": (absent+[(old[j][0], t+40)], False),
            "origin": ([(a, x+37) for a, x in old], True),
            "both": (mixed+[repl], True), "wrong": (absent+[(task["wrong"], t)], False),
            "late": (absent+[(b, t+40)], False), "early": (absent+[(b, t-36)], False),
            "alone": ([repl], False)}
    if not redundant:
        held["new"] = (absent+[repl], True)
    def pack(rows):
        return {k: (encode(old, seq), y) for k, (seq, y) in rows.items()}
    train, test = pack(core), pack(held)
    assert all(x != z for x, _ in train.values() for z, _ in test.values())
    return old, {k: train[k] for k in start}, train, test


if __name__ == "__main__":
    draw(int(sys.argv[1]) if len(sys.argv)>1 else secrets.randbits(256))
    for group in SIZES:
        for _, _, task in examples(group):
            for source in ("blank", "busy"):
                trials(task, source)
