"""U05.20. Paired comparisons, Holm correction and fixed-structure removals."""
import json
from pathlib import Path
from collections import Counter
from report import read
from score import MODES, POS, cuts


def adjust():
    pairs = []
    for group in ("transfer", "removal"):
        pairs.extend(json.loads(Path(f"work/{group}.json").read_text())["pairs"])
    assert len(pairs) == 7
    highest = 0.
    for i, p in enumerate(sorted(pairs, key=lambda x: x["p"])):
        highest = max(highest, min(1., (7-i)*p["p"]))
        p["holm"] = highest
    return pairs


def frozen(item, name, task):
    if not item["K1"]["admitted"]:
        return None
    t = item[name]["frozen"]
    expected = dict(center=task["target"]["origin"]-37, **task["target"])
    pos = all(v <= t[k] <= v+500 for k, v in expected.items())
    neg = all(t[k] == -1 for k in task["negatives"] if k not in ("extra", "empty"))
    return pos and neg


def evaluate(tasks):
    table = {}
    for mode in MODES:
        baseline = Counter()
        for task in tasks:
            m = task["modes"][mode]
            k = m["K1"]
            baseline["admitted"] += k["admitted"]
            baseline["ok"] += k["ok"]
            baseline["full"] += k["full"]
            baseline["with_budget_stop"] += "budget" in m["reasons"]
            baseline["unstable"] += bool(k["sensitive"] or k["uncertain"])
        table[mode] = baseline
        for name, _ in cuts(mode, []):
            c = Counter()
            for task in tasks:
                item = task["modes"][mode]
                c["reference"] += item["K1"]["ok"]
                r = item[name]["K1"]
                original = frozen(item, name, task)
                c["available"] += original is not None
                c["same"] += bool(original)
                c["refused"] += not r["admitted"]
                c["ok"] += r["ok"]
                c["gained"] += r["ok"] and not item["K1"]["ok"]
                c["lost"] += item["K1"]["ok"] and not r["ok"]
                c["sensitive"] += len(r["sensitive"])
                c["boundary"] += r["uncertain"]
                if r["admitted"]:
                    c["misses"] += len(r["missed"])
                    c["positive"] += len(POS)
                    c["false"] += sum(n not in ("extra", "empty") for n in r["errors"])
                    c["negative"] += sum(n not in ("extra", "empty") for n in task["negatives"])
            assert c["ok"] == c["reference"]+c["gained"]-c["lost"]
            table[mode+"-"+name] = c
    return table


def insertion_bounds(families):
    # Descriptive, after the primary comparison. A necessary condition for
    # a separating threshold is max(extra) < max(center inside window).
    stats = {}
    seen = set()
    for line in Path("work/insert.jsonl").read_text().splitlines():
        ix, tag, mode, empty, solved, answer, stable, margin = json.loads(line)
        key = ix, tag, mode, empty
        assert key not in seen
        seen.add(key)
        k = families[ix][tag]["modes"][mode]["K1"]
        assert k["admitted"] and k["ok"] == solved
        _, center, threshold = k["bounds"]
        difference = margin-(center-threshold)
        c = stats.setdefault(mode+("-empty" if empty else ""), Counter())
        c["count"] += 1
        c["solved"] += solved
        c["above"] += difference > 2e-10
        c["below"] += difference < -2e-10
        c["tied"] += abs(difference) <= 2e-10
        c["solved_above"] += solved and difference > 2e-10
        c["premature"] += answer < families[ix][tag]["target"]["origin"]-37
        if c["count"] == 1 or difference < c["minimum"]:
            c["minimum"] = difference
        if c["count"] == 1 or difference > c["maximum"]:
            c["maximum"] = difference
    return stats


def main():
    families = read("removal")
    result = dict(pairs=adjust(), insertion=insertion_bounds(families))
    for tag in [*families[0], "all"]:
        tasks = [t for f in families for k, t in f.items() if tag in (k, "all")]
        result[tag] = evaluate(tasks)
        if tag in ("P03", "all"):
            print(tag, "baseline frozen refused refit gained lost unstable boundary misses false")
            for key, c in result[tag].items():
                if "-" in key:
                    print(key, *(c[k] for k in ("reference", "same", "refused", "ok", "gained", "lost",
                                               "sensitive", "boundary", "misses", "false")))
    for p in result["pairs"]:
        print(*p["pair"], p["wins"], p["losses"], p["interval"], p["holm"], p["upper_disagreement"])
    summary = json.loads(Path("work/removal.json").read_text())
    for m in MODES:
        c = summary["P03"][m]["K1"]
        print(m, c["totals"], c["reasons"], round(c["balanced"], 5), round(c["latency"], 3))
    with open("work/contribution.json", "x") as f:
        json.dump(result, f, indent=1)


if __name__ == "__main__":
    main()
