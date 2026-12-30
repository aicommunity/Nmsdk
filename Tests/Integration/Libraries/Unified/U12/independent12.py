"""Reconstruct targets and check paired U10/U11 JSON records without simulator imports."""
from bisect import bisect_right
from itertools import pairwise


def _ok(ref, out):
    # A perfect ordered matching is necessarily the ordinal pairing on both lines.
    return out is not None and len(out) == 2 and all(
        len(a) == len(b) and all(abs(x-y) <= 2 for x, y in zip(a, b))
        for a, b in zip(ref, out))


def _cost(a, b):
    # Prefix edit distance: minimise deletions + insertions, then absolute timing error.
    prev = [(j, 0) for j in range(len(b)+1)]
    for i, x in enumerate(a, 1):
        cur = [(i, 0)]
        for j, y in enumerate(b, 1):
            edits, error = min(prev[j], cur[-1])
            best = (edits+1, error)
            if abs(x-y) <= 2:
                e, z = prev[j-1]
                best = min(best, (e, z+abs(x-y)))
            cur.append(best)
        prev = cur
    edits, error = prev[-1]
    return (len(a)+len(b)-edits)//2, error


def _check(ref, record, mode, relative):
    out, s = record["got"], record["score"]
    assert s["invalid"] == (out is None)
    if out is not None:
        assert all(line == sorted(line) for line in out)
    assert s["ok"] == _ok(ref, out) and s["exact"] == (ref == out)
    assert s.get("relative_n", 0) == (relative is not None)
    if relative is not None:
        assert s["relative_ok"] == _ok(relative, out) and s["relative_exact"] == (relative == out)
    if mode == "actual" and out is not None:
        pairs, cost = zip(*(_cost(x, y) for x, y in zip(ref, out, strict=True)))
        assert (s["matched"], s["timing"]) == (sum(pairs), sum(cost))
        assert s["miss"] == sum(map(len, ref))-sum(pairs)
        assert s["extra"] == sum(map(len, out))-sum(pairs)


def _schedule(t):
    end = t["onset"]+t["end"]
    for _ in t["order"]:
        for sign in (1, -1):
            for offset in (0, t["noise"][-1]):
                yield "standard", [sign], [end+offset]
            for shift in (-10, 10):
                yield "stretch", [sign], [end+shift]
                yield "stress", [sign], [end]
    for gap in (24, 56):
        for sign in (1, -1):
            for nxt in (sign, -sign):
                yield f"pair{gap}", [sign, nxt], [30+t["end"], 30+2*t["end"]+gap]
    yield "quiet", [], []


def _variants(part):
    if part == "standard":
        for d in (56, 72, 88, 40, 104):
            yield ("inside" if 48 < d < 96 else "outside"), [d]
    elif part == "stretch":
        yield part, [72]
    elif part == "pair24":
        yield "crowded", [56, 88]
    elif part == "pair56":
        yield "pair", [56, 88]
        yield "reverse", [88, 56]
        yield "repeat", [56, 56]
        yield "late", [56, 88]
    elif part == "quiet":
        yield part, []


def _launch(row, labels):
    actual = [[tick, int(y < 0)] for tick, y in sorted(
        (tick, y) for y, line in zip(labels, row["detectors"], strict=True) for tick in line)]
    ideal, timed = [], []
    valid = len(actual) == len(row["ends"])
    for end, y in zip(row["ends"], row["truth"], strict=True):
        ch = int(y < 0)
        ideal.append([end+22, ch])
        hits = [(tick, k) for tick, k in actual if end <= tick <= end+80]
        if hits:
            timed.append([hits[0][0], ch])
        valid &= len(hits) == 1 and hits[0][1] == ch
    assert valid == row["recognition"]["class_ok"]
    starts = dict(ideal=ideal, timed=timed, actual=actual)
    for name, events in starts.items():
        assert row["starts"][name] == [[u for u, k in events if k == ch] for ch in (0, 1)]
    return starts, valid and bool(ideal)


def _constant(t, starts):
    out = [[], []]
    for u, ch in starts:
        for line in (0, 1):
            begin = u+t["first"]+7*line
            middle = t["split"] if line == ch else t["span"]-t["split"]
            out[line].extend((begin, begin+middle, begin+t["span"]))
    return [sorted(line) for line in out]


def _variable(t, starts, ds, rule):
    out = [[], []]
    for (u, ch), d in zip(starts, ds, strict=True):
        step = d if rule == "1" else 2*d+t["bias"]
        out[ch].extend(u+t["first"]+7*ch+j*step for j in range(3))
    return [sorted(line) for line in out]


def _simple(learned, starts, a, b, method):
    d = b-a
    out = [[], []]
    for tick, ch in starts:
        if method != "fixed" and tick < b:
            continue
        samples = learned[ch]
        low, high = samples[48], samples[96]
        if method == "fixed":
            times = samples[64]
        elif method == "nearest":
            times = samples[min(samples, key=lambda x: (abs(x-d), x))]
        elif method == "copy":
            times = [low[0]+j*d for j in range(3)]
        else:
            times = [x+round((y-x)*(d-48)/48) for x, y in zip(low, high)]
        out[ch].extend(tick+x for x in times)
    return [sorted(line) for line in out]


def _pair(row, stats, valid):
    signals, ds, aa, bb = (row[k] for k in ("signals", "ds", "aa", "bb"))
    assert signals == sorted(signals)
    first = [u for u, slot in signals if bb[0] <= u < aa[1] and slot+40 == ds[0]]
    second = [u for u, slot in signals if u >= bb[1] and slot+40 == ds[1]]
    counts = stats.setdefault(row["part"], dict(n=0, fresh=0, both=0, first_only=0, ready=0))
    counts["n"] += 1
    counts["fresh"] += bool(second)
    counts["both"] += len(signals) == 2 and bool(first and second)
    counts["first_only"] += len(signals) == 1 and bool(first)
    actual = row["starts"]["actual"]
    counts["ready"] += bool(valid and second and second[0] <= actual[1][0])
    # Reconstruct pending commands between successive A events by interval lookup.
    issued = []
    for tick, ch in actual:
        i = bisect_right(aa, tick)
        messages = [u for u, slot in signals if bisect_right(aa, u) == i]
        if messages:
            issued.append([max(tick, messages[0]), ch])
    return issued


def verify(t, c, v):
    """Audit one paired family. Return per-family baseline and message counts."""
    baseline, signals = {}, {}
    labels = [m["label"] for m in c["steps"][-1]["network"]["upper"]]
    assert labels == [m["label"] for m in v["steps"][-1]["network"]["upper"]]
    teachers = {rule: [{d: _variable(t, [[0, ch]], [d], rule)[ch] for d in (48, 64, 80, 96)}
                       for ch in (0, 1)] for rule in ("1", "2")}
    rows = iter(v["rows"])
    for (part, truth, ends), x in zip(_schedule(t), c["rows"], strict=True):
        assert (x["part"], x["truth"], x["ends"]) == (part, truth, ends)
        starts, valid = _launch(x, labels)
        fixed = _constant(t, starts["ideal"])
        assert fixed == x["want"] and set(x["responses"]) == {"parallel", "record"}
        for method, records in x["responses"].items():
            assert records.keys() == starts.keys()
            for mode, record in records.items():
                rel = _constant(t, starts["actual"]) if mode == "actual" and valid else None
                _check(fixed, record, mode, rel)
                if method == "record":
                    lines = x["starts"][mode]
                    ok = all(all(0 <= u <= 780 for u in line) and
                             all(b-a > 20 for a, b in pairwise(line)) for line in lines)
                    assert record["got"] == (_constant(t, starts[mode]) if ok else None)
        for group, ds in _variants(part):
            r = next(rows)
            assert (r["part"], r["truth"], r["ends"], r["ds"]) == (group, truth, ends, ds)
            # Each sensor variant must reproduce the direction-only detector trace.
            assert r["observed"] == x["detectors"] and r["starts"] == starts
            assert r["rec"] == x["recognition"] and r["answers"].keys() == teachers.keys()
            aa = [t["onset"]+t["offset"]] if ds else []
            modes = set(starts)
            if len(ds) == 2:
                second = ends[-1]-88 if group == "late" else ends[0]+t["offset"]+int(part[-2:])
                aa = [30+t["offset"], second]
                modes.update(("first", "wait"))
            elif ds:
                modes.update(("memory", "reset", "swapped"))
            assert aa == r["aa"] and [a+d for a, d in zip(aa, ds)] == r["bb"]
            if len(ds) == 2:
                issued = _pair(r, signals, valid)
            for rule, ans in r["answers"].items():
                want = _variable(t, starts["ideal"], ds, rule)
                own = _variable(t, starts["actual"], ds, rule) if valid else None
                assert want == ans["target"] and modes == ans["modes"].keys()
                for mode, item in ans["modes"].items():
                    _check(want, item, mode, own)
                    if valid and mode == "wait":
                        assert len(issued) == item["score"]["issued_count"]
                        ready = len(issued) == len(ds)
                        assert item["score"]["effective_ok"] == (
                            ready and _ok(_variable(t, issued, ds, rule), item["got"]))
                    if valid and mode == "swapped":
                        donor = _variable(t, starts["actual"], [r["other"]], rule)
                        assert item["score"]["donor"] == _ok(donor, item["got"])
                if group in ("inside", "outside"):
                    for mode in ("ideal", "actual"):
                        for method in ("fixed", "nearest", "copy", "formula"):
                            key = f"{rule}-{group}-{mode}-{method}"
                            count = baseline.setdefault(key, dict(n=0, ok=0))
                            y = _simple(teachers[rule], starts[mode], aa[0], r["bb"][0], method)
                            count["n"] += 1
                            count["ok"] += _ok(want, y)
    assert next(rows, None) is None
    for count in baseline.values():
        count["full"] = int(count["ok"] == count["n"])
    return dict(baseline=baseline, signals=signals)
