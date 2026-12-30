"""Generate matched, target-disjoint families. Run once before scoring."""
import hashlib
import json
import random
import secrets
from pathlib import Path

IDS = [12, 73, 105, 181, 232, 314, 401, 527, 603]
SIZES = dict(dev=4, tune=8, transfer=160, removal=160)
SHAPES = {"P01": [6], "P02": [5, 1], "P03": [3, 3], "P04": [2, 2, 2],
          "P05": [3, 1, 1, 1], "P06": [1]*6, "E01": [3, 3, 0, 0, 0],
          "T01": [2, 2], "T02": [4, 4], "T03": [4, 2], "T04": [3],
          "T05": [1, 1, 1], "T06": [3, 3]}


def family(seed, used):
    r = random.Random(seed)
    timelines = {}
    for n in (3, 4, 6, 8, 0):
        # T06 stretches only the intervals of the six-event series.
        for _ in range(10000):
            if n:
                ticks = [r.randrange(35, 66)]
                for i in range(1, n):
                    ticks.append(ticks[-1] + r.randint(65, 81 if n == 8 else 88))
            else:
                ticks = [t+16*i for i, t in enumerate(timelines[6][0])]
            signature = tuple(t-ticks[0] for t in ticks)
            if signature not in used:
                break
            if not n:
                raise ValueError("colliding stretched task")
        else:
            raise ValueError("depleted independent tasks")
        used.add(signature)
        order = list(range(n))
        r.shuffle(order)
        timelines[n] = ticks, order if n else timelines[6][1]

    tasks = {}
    for tag, sizes in SHAPES.items():
        ticks, order = timelines[0 if tag == "T06" else sum(sizes)]
        labels = [a for a, count in zip(IDS, sizes) for _ in range(count)]
        tasks[tag] = [len(sizes), [[labels[i], t] for i, t in zip(order, ticks, strict=True)]]
    return tasks


def inputs(task):
    """The first group is available to the learner. All others stay hidden."""
    count, pairs = task
    ids = IDS[:count]
    n = len(pairs)
    active = sorted(set(a for a, t in pairs))

    def encode(data):
        lines = {a: [] for a in ids}
        for a, t in data:
            assert 0 < t < 780
            lines[a].append(t)
        for ts in lines.values():
            assert all(y-x > 20 for x, y in zip(ts, ts[1:]))
        return lines

    def shifted(offsets):
        return encode((a, t+d) for (a, t), d in zip(pairs, offsets, strict=True))

    train = dict(center=encode(pairs), quiet=encode([]))
    if len(active) > 1:
        for i, addr in enumerate(active):
            train[f"line{i+1:02}"] = encode(p for p in pairs if p[0] == addr)
    for i in range(n):
        train[f"omit{i+1:02}"] = encode(pairs[:i]+pairs[i+1:])
    for s, d in enumerate((5, -5)):
        train[f"edge{s+1:02}"] = shifted([(-1)**j*d for j in range(n)])

    test = dict(origin=shifted([37]*n), near=shifted([5]+[0]*(n-1)),
                mixed=shifted([(-3, 1, 5, -2, 4, -5, 0, 2)[i] for i in range(n)]))
    for j in (0, n//2, n-1):
        test[f"far{j+1:02}"] = shifted([40*int(i == j) for i in range(n)])
    if len(active) > 1:
        x = next(i for i, (a, t) in enumerate(pairs) if a != pairs[0][0])
        copy = list(pairs)
        copy[0] = pairs[x][0], pairs[0][1]
        copy[x] = pairs[0][0], pairs[x][1]
        test["swap"] = encode(copy)
    if n >= 4:
        test["drop"] = encode(pairs[1:-1])
    test["extra"] = encode(pairs+[(pairs[0][0], pairs[-1][1]+40)])
    if len(ids) > len(active):
        test["empty"] = encode(pairs+[(ids[-1], pairs[-1][1]+40)])

    def key(lines):
        return tuple(tuple(ts) for ts in lines.values())

    # If double omission equals an isolated-line calibration, never score it.
    if "drop" in test and test["drop"] in train.values():
        del test["drop"]
    assert len(set(map(key, test.values()))) == len(test)
    assert not set(map(key, train.values())).intersection(map(key, test.values()))
    return train, test


def materialize(folder, seed):
    folder.mkdir(exist_ok=False)
    (folder/"seed.txt").write_text(str(seed)+"\n")
    root = random.Random(seed)
    used, seen = set(), {}
    for group, size in SIZES.items():
        with (folder/(group+".jsonl")).open("x") as f:
            accepted = 0
            while accepted < size:
                proposals = set(used)
                tasks = family(root.getrandbits(256), proposals)
                current = set()
                for tag, task in tasks.items():
                    learn, unseen = inputs(task)
                    # Compare all actual presentations across partitions.
                    for data in [*learn.values(), *unseen.values()]:
                        k = tuple(tuple(ts) for ts in data.values())
                        if any(k):
                            current.add(k)
                # Single pulses, partial lines and silence can recur. Protect
                # all nontrivial views, including negative test inputs.
                if any(k in seen and group not in seen[k] and sum(map(len, k)) > 1
                       for k in current):
                    continue
                used = proposals
                accepted += 1
                for k in current:
                    seen.setdefault(k, set()).add(group)
                print(json.dumps(tasks, separators=(",", ":")), file=f)
    # Isolated lines and short partial views can recur across tasks. Count
    # these separately. The learner has no cross-task state.
    print("relative source schedules", len(used))
    print("shared nonempty presentations by event count")
    from collections import Counter
    print(Counter(sum(map(len, k)) for k, v in seen.items() if len(v) > 1))
    for path in sorted(folder.glob("*")):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path)


if __name__ == "__main__":
    import sys
    materialize(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else secrets.randbits(256))
