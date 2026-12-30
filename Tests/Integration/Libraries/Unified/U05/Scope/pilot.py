"""Evaluate sample planning only on the pilot. No updates to methods."""
from pathlib import Path
import gzip
import json
import numpy as np
from scipy.stats import binom

rows = [json.load(gzip.open(p)) for p in sorted(Path("work/tune").glob("*.json.gz"))]
assert len(rows) == 8
for pair in ["AS", "HA"]:
    print(pair, "discordant on P03", sum(
        len({r["tasks"]["P03"]["modes"][m]["K1"]["ok"] for m in pair}) > 1 for r in rows))
print("CPU range", min(r["seconds"] for r in rows), max(r["seconds"] for r in rows))

# Exact two-sided McNemar power conditional on the number of discordant pairs.
# Check a grid of assumed discordance probabilities at an absolute effect of .35.
m = np.arange(161)
k = binom.isf(.025/7, m, .5).astype(int)+1
powers = []
for q in np.linspace(.35, 1, 651):
    p = .5+.175/q
    reject = binom.sf(k-1, m, p) + binom.cdf(m-k, m, p)
    powers.append(binom.pmf(m, 160, q) @ reject)
print("lowest grid power", min(powers))
