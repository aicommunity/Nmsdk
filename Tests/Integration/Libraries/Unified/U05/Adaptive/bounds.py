"""Post-selection diagnostic on the verified queries. No change of probe order.

A positive final shift beyond H requires all five observations if an unread
response is allowed to be silent. Otherwise a single decisive response, when
one is needed, would suffice if its position were known. This is a lower
bound, not an achievable protocol. Exclude the baseline deadline 1020.
"""
import json
from collections import Counter
from pathlib import Path

from check_queries import GUARDS, caps, clocks, require, table


def main():
    old = Path("../U05-12/work/series12")
    base = Path("../U05-09/work/series09")
    cache, stats = {}, {}
    audit = json.loads(Path("work/check_queries.json").read_text())
    require(audit["ok"], "check queries first")
    cases = {}
    for row in table(Path("work/queries.tsv")):
        d = int(row["deadline"])
        if d == 1020:
            continue
        key = row["key"]
        if key not in cache:
            folder = old/key
            _, _, best = clocks(folder, base/("D"+key[-2:])/"reference.tsv")
            times = list(map(int, (folder/"probes.tsv").read_text().split()[1:]))
            cache[key] = best, times
        best, times = cache[key]
        guard, order, h, n = int(row["guard"]), row["order"], int(row["h"]), int(row["n"])
        label = next(k for k, g in GUARDS.items() if guard == g)+order
        data = stats.setdefault(label, Counter())
        low = best[order, 0]
        if best[order, 20] == low:
            require(n == 0 and h == low, "unnecessary query")
            lower = 0
        elif h != low:
            require(n == 5, "unchecked possible silence")
            lower = 5
        else:
            decisive = [i for i, t in enumerate(times, 1)
                        if best[order, caps([t], d, guard)[-1]] == low]
            require(decisive and n == min(decisive), "first decisive response")
            lower = 1
        data.update(cases=1, must_read_all=int(lower == 5), one_decisive=int(lower == 1),
                    minimum=lower, probes=n, avoidable_at_most=n-lower)
        token = key, d, label
        require(token not in cases, "duplicate condition")
        cases[token] = lower

    require(len(cases) == 56*101*4, "incomplete comparisons")
    for label, data in stats.items():
        cost = audit["range"]["both"][label]["cost"]
        require(data["probes"] == cost["probes"] and data["cases"] == cost["cases"], label)
        data["minimum_excess_over_A"] = data["minimum"]+cost["growth_minus_A"]
    with Path("work/bounds.json").open("x") as out:
        json.dump(stats, out, indent=2)
        out.write("\n")
    print(stats)


if __name__ == "__main__":
    main()
