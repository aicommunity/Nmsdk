"""Score recorded output fronts without using detector or training metadata.

Ticks on each line are nonnegative and nondecreasing. Equal ticks remain
separate events. Match within each line first, maximizing the number of
pairs within the inclusive tolerance and then minimizing total absolute
timing error. Ties prefer pairing the current fronts, then skipping the
observed front, then skipping the target. This fixes which events remain
available for the secondary wrong-line diagnostic.
"""
from itertools import pairwise
from operator import index


def _integer(value):
    if isinstance(value, bool):
        raise TypeError("expected an integer tick")
    value = index(value)
    if value < 0:
        raise ValueError("negative tick or tolerance")
    return value


def _line(events):
    times = tuple(map(_integer, events))
    if any(b < a for a, b in pairwise(times)):
        raise ValueError("fronts out of order")
    return times


def _align(target, actual, tol):
    """Return pairs of indices. Uncrossing preserves feasibility and cannot
    increase absolute error, so an ordered optimum exists even with ties.
    """
    n, m = len(target), len(actual)
    if not n or not m:
        return []
    # Suffix scores are (pair count, negative total absolute error).
    # Store only two rows of scores and a byte per traceback decision.
    decisions = [bytearray(m) for _ in range(n)]
    below = [(0, 0)] * (m + 1)
    for i in reversed(range(n)):
        row = [(0, 0)] * (m + 1)
        for j in reversed(range(m)):
            best, action = below[j], 1
            if row[j + 1] >= best:
                best, action = row[j + 1], 2
            error = abs(target[i] - actual[j])
            if error <= tol:
                count, negative_cost = below[j + 1]
                candidate = (count + 1, negative_cost - error)
                if candidate >= best:
                    best, action = candidate, 3
            row[j] = best
            decisions[i][j] = action
        below = row
    pairs = []
    i = j = 0
    while i < n and j < m:
        action = decisions[i][j]
        if action == 3:
            pairs.append((i, j))
        if action != 2:
            i += 1
        if action != 1:
            j += 1
    return pairs


def _substitutions(missing, extras, tol):
    """Maximum number of disjoint residual pairs on different lines.

    A greedy assignment can steal the only compatible event of another
    line. Search alternating paths iteratively to avoid recursion limits.
    """
    if not missing or not extras:
        return 0
    neighbors = [[j for j, (b, u) in enumerate(extras) if a != b and abs(t - u) <= tol]
                 for a, t in missing]
    left = [-1] * len(missing)
    right = [-1] * len(extras)
    for start in range(len(missing)):
        parents = {}
        pending = [start]
        while pending:
            i = pending.pop()
            for j in neighbors[i]:
                if j in parents:
                    continue
                parents[j] = i
                if right[j] != -1:
                    pending.append(right[j])
                    continue
                while j != -1:
                    i = parents[j]
                    old = left[i]
                    left[i], right[j] = j, i
                    j = old
                pending.clear()
                break
    return sum(j != -1 for j in left)


def score(target, actual, tol=2):
    """Compare corresponding lines. Return integer counts and tick sums.

    wrong_line is a subset of both miss and extra, with no change to either
    count or to timing. early and tail count extra fronts strictly outside
    the global target span extended by tol on both sides. With no target
    fronts, every observed event is extra and neither boundary exists.

    first_error compares the first fronts whenever both lines are nonempty.
    Internal intervals are compared by ordinal position only on lines with
    equal event counts, independently of tolerance. These diagnostics include
    failed trials and may overlap. timing covers only matched pairs.
    """
    tol = _integer(tol)
    missing, extras = [], []
    matched = timing = first_error = interval_error = intervals = 0
    start = end = None
    for line, (x, y) in enumerate(zip(target, actual, strict=True)):
        x, y = _line(x), _line(y)
        if x:
            start = x[0] if start is None else min(start, x[0])
            end = x[-1] if end is None else max(end, x[-1])
        if x and y:
            first_error += abs(x[0] - y[0])
        if len(x) == len(y):
            for (a, b), (u, v) in zip(pairwise(x), pairwise(y), strict=True):
                interval_error += abs((b - a) - (v - u))
                intervals += 1
        pairs = _align(x, y, tol)
        matched += len(pairs)
        timing += sum(abs(x[i] - y[j]) for i, j in pairs)
        used_x = {i for i, j in pairs}
        used_y = {j for i, j in pairs}
        missing.extend((line, t) for i, t in enumerate(x) if i not in used_x)
        extras.extend((line, t) for j, t in enumerate(y) if j not in used_y)
    ok = int(not missing and not extras)
    return dict(ok=ok, exact=int(ok and timing == 0),
                miss=len(missing), extra=len(extras),
                wrong_line=_substitutions(missing, extras, tol),
                early=sum(t < start - tol for _, t in extras) if start is not None else 0,
                tail=sum(t > end + tol for _, t in extras) if end is not None else 0,
                first_error=first_error, interval_error=interval_error,
                intervals=intervals, timing=timing, matched=matched)


def selftest():
    from itertools import combinations_with_replacement

    # Enumerate every partial injection, including crossing assignments.
    def exhaustive(xs, ys, tol):
        if not xs or not ys:
            return 0, 0
        best = exhaustive(xs[1:], ys, tol)
        for j, y in enumerate(ys):
            delta = abs(xs[0] - y)
            if delta <= tol:
                count, cost = exhaustive(xs[1:], ys[:j] + ys[j+1:], tol)
                best = max(best, (count + 1, cost - delta))
        return best

    samples = [v for n in range(4) for v in combinations_with_replacement(range(4), n)]
    for xs in samples:
        for ys in samples:
            for tol in (0, 1, 2):
                v = score([xs], [ys], tol)
                assert (v["matched"], -v["timing"]) == exhaustive(xs, ys, tol)
                assert v["miss"] + v["matched"] == len(xs)
                assert v["extra"] + v["matched"] == len(ys)
                assert v["exact"] == int(xs == ys)
                assert v["wrong_line"] == 0
                assert all(type(value) is int for value in v.values())
    assert _align([1, 3], [2], 1) == [(0, 0)]
    assert _align([2], [1, 3], 1) == [(0, 0)]
    assert score([[], []], [[], []])["exact"] == 1
    quiet = score([[], []], [[0, 0], [8]])
    assert quiet["extra"] == 3 and not (quiet["early"] or quiet["tail"])
    swapped = score([[1], [0], []], [[], [], [0, 2]], 1)
    assert swapped["miss"] == swapped["extra"] == swapped["wrong_line"] == 2
    assert not swapped["ok"] and not swapped["matched"]
    assert score([[8], [8]], [[8, 8], []])["wrong_line"] == 1
    assert score([[10]], [[7, 8, 10, 12, 13]]) == dict(
        ok=0, exact=0, miss=0, extra=4, wrong_line=0, early=1, tail=1,
        first_error=3, interval_error=0, intervals=0, timing=0, matched=1)
    assert score([[2, 8], [9]], [[4, 7], [8]]) == dict(
        ok=1, exact=0, miss=0, extra=0, wrong_line=0, early=0, tail=0,
        first_error=3, interval_error=3, intervals=1, timing=4, matched=3)
    for x, y, tol in (([[]], [], 2), ([[4, 3]], [[]], 2), ([[]], [[-1]], 2),
                      ([[]], [[]], -1), ([[1.5]], [[]], 2)):
        try:
            score(x, y, tol)
        except (ValueError, TypeError):
            continue
        raise AssertionError((x, y, tol))
    print("line matching, brute-force comparison and timing diagnostics OK")


if __name__ == "__main__":
    selftest()
