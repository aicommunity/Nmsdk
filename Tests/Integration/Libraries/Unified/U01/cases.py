"""U01. Create the immutable input list on a server before native playback."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

folder = Path("protocol")
assert not (folder / "cases.json").exists(), "use a fresh directory"
def check(name, digest):
    assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
check("example.py", "a86cf98f46838734fc94fa3e749bd272b9fe01850c383e6c53602b05692b10a9")
check("iris_delays.txt", "0567a0d512a8f0d9963dde5422152919c54ca9799da772e620146dc746947b37")
check("waves51.csv", "8b708c5581666ce386e09c8533e200942884c03ce201753a5e8ea7fa7d719c7c")
iris = [float(t) for t in (folder / "iris_delays.txt").read_text().splitlines()[50].split()]
with Path(sys.argv[1]).open(newline="") as stream:
    assert [float(t) for t in next(r for r in csv.reader(stream) if r[0] == "51")[1:]] == iris
r03 = [int(x) for x in re.search(r"^g=\(([\d,]+)\)", (folder / "example.py").read_text(), re.M)[1].split(",")]
assert r03 == [20, 118, 288, 520]
cases = {}
def case(name, samples, ticks, starts=None, gap=0, hz=20000, category="exact", legacy=-1, horizon=None):
    assert name not in cases and samples and samples[0]
    starts = [0] if starts is None else starts
    assert len(samples) == len(starts) and all(len(v) == len(samples[0]) for v in samples)
    for sample in samples:
        for line in sample:
            assert line == sorted(line) and all(0 <= t < ticks for t in line)
    cases[name] = dict(samples=samples, ticks=ticks, starts=starts, gap=gap,
                       hz=hz, category=category, legacy=legacy, horizon=horizon or ticks)

# Reference timing is declared separately from the input conversion.
# The historical iris comparison observes the first input only, before any iteration ends.
for mode in (0, 2):
    case("iris_source_%02d" % mode, [[[t] for t in [500, 400, 451, 417, 601]]], 640,
         hz=2000, legacy=mode, category="source")
    cases["iris_source_%02d" % mode]["delays"] = iris
case("iris_direct", [[[t] for t in [500, 400, 451, 417, 600]]], 1334, hz=2000)
cases["iris_direct"]["absolute_seconds"] = [0.1 + t for t in iris]
case("iris_grid", [[[t] for t in [500, 400, 451, 417, 601]]], 1334, hz=2000)
case("packet_R03", [[r03]], 1600)
case("silent", [[[], [], []]], 90)
case("edges", [[[0, 79], [], [0, 35, 79], [35]]], 110, horizon=80)
case("unequal", [[[20, 80, 520], [20, 180, 520], [], [0], [1, 45, 98, 134, 200]]], 600)
case("exchanged", [[[20, 180, 520], [20, 80, 520], [], [0], [1, 45, 98, 134, 200]]], 600)
for dt in [0, 19, 20, 21, 40]:
    case("spacing_%02d" % dt, [[[10, 10 + dt], [10]]], 95,
         category="unresolved" if dt <= 20 else "exact")
case("same_tick_lines", [[[0], [0], [0], [], [0]]], 50)
case("long", [[list(range(0, 21 * (f + 1), 21)) if f % 4 else [] for f in range(18)]], 450)
# No model reset between samples. First start + last onset + width + gap.
case("stream", [[[0, 60], [30]], [[22], [8, 39, 78]], [[], [9]]],
     250, [0, 90, 198], gap=10)
case("stream_zero", [[[0, 60], [30]], [[0], [0, 30]]],
     180, [0, 90], gap=10, category="boundary")
case("stream_flat", [[[0, 60, 90], [30, 90, 120]]], 180)
case("boundary_equal", [[[0, 60], [30]], [[0], [0, 30]]],
     180, [0, 80], gap=0, category="boundary")
for dt in [21, 22]:
    case("restart_%02d" % dt, [[[10]], [[0, dt]]], 105, [0, 30], category="boundary")
case("offgrid", [[[11, 33, 55]]], 90)
cases["offgrid"]["absolute_seconds"] = [10.25/20000, 32.75/20000, 54.001/20000]
(folder / "cases.json").write_text(json.dumps(cases, indent=2, allow_nan=False) + "\n")
print(len(cases), "cases prepared")
