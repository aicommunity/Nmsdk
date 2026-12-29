"""Independent E10 stem recurrence and exhaustive U05.05 native replay at 20 kHz."""
import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import json
import math
from pathlib import Path
from statistics import median
from typing import NamedTuple


N = 1600
PA = 0.019279869369902336
HZ = 20000
START = {12: 20, 73: 60}
END = 520
WIDTH = 20
GAINS = {"12": 1.2, "16": 1.6}
BANDS = ("start_21_40", "start_41_80", "interior", "end_41_80", "end_21_40")


@lru_cache(maxsize=2048)
def active(raw: bytes, gain: float) -> bytes:
    """Return all binary samples, including both edges. Each call starts at rest."""
    if not isinstance(raw, bytes) or len(raw) != N or raw.translate(None, b"\x00\x01"):
        raise ValueError("expected 1600 binary input levels")
    if not math.isfinite(gain) or gain < 0:
        raise ValueError("invalid feedback gain")
    if gain == 0:
        return raw
    state = potential = 0.0
    exc, inh = -1.0, 1.0
    previous = older = False
    out = bytearray(N)
    normal, recovery = 0.001 * HZ, 0.00025 * HZ
    integration = 0.00144 * HZ
    for k, pulse in enumerate(raw):
        # Inertial and both channels see feedback recorded two samples ago.
        state += (pulse - state) / (recovery if older and not pulse else normal)
        feedback = gain * older
        exc += (state - 1.0 - feedback - exc) / 5.0
        inh += (1.0 - feedback - inh) / 5.0
        # The stabilizer, in contrast, reads the immediately preceding output.
        drive = -PA if previous else exc + inh
        potential += (drive - potential) / integration
        high = potential >= PA or (previous and potential >= 0.0)
        out[k] = high
        older, previous = previous, high
    return bytes(out)


class Observation(NamedTuple):
    middle: int
    inputs: tuple
    rises: tuple
    falls: tuple
    bits: bytes


def band(row):
    left, right = row.middle - row.inputs[0], END - row.middle
    if left <= 80:
        return "start_21_40" if left <= 40 else "start_41_80"
    if right <= 80:
        return "end_21_40" if right <= 40 else "end_41_80"
    return "interior"


def replay(path, gain):
    expected = {(addr, t) for addr, start in START.items() for t in range(start+21, END-20)}
    by_line = {addr: [] for addr in START}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if next(rows, None) != ["address", "middle", "bits"]:
            raise ValueError(f"{path}: wrong header")
        for fields in rows:
            if len(fields) != 3:
                raise ValueError(f"{path}:{rows.line_num} row width")
            addr, t, text = int(fields[0]), int(fields[1]), fields[2]
            if (addr, t) not in expected:
                raise ValueError(f"{path}:{rows.line_num} duplicate or unexpected pair {(addr, t)}")
            expected.remove((addr, t))
            if len(text) != N or set(text) - {"0", "1"}:
                raise ValueError(f"{path}:{rows.line_num} invalid bit string")
            observed = bytes(ord(c) - 48 for c in text)
            source = (START[addr], t, END)
            raw = bytearray(N)
            for tick in source:
                raw[tick:tick+WIDTH] = b"\x01" * WIDTH
            predicted = active(bytes(raw), gain)
            if observed != predicted:
                k = next(k for k in range(N) if observed[k] != predicted[k])
                raise ValueError(f"{path} address {addr}, middle {t}, tick {k}: "
                                 f"native {observed[k]}, calculated {predicted[k]}")
            rises = tuple(k for k, x in enumerate(observed) if x and (k == 0 or not observed[k-1]))
            falls = tuple(k for k, x in enumerate(observed) if k and not x and observed[k-1])
            by_line[addr].append(Observation(t, source, rises, falls, observed))
    if expected:
        raise ValueError(f"{path}: missing {len(expected)} rows, first {min(expected)}")
    return {str(addr): sorted(rows) for addr, rows in by_line.items()}


def stats(values):
    values = list(values)
    if not values:
        return dict(n=0, minimum=None, median=None, maximum=None)
    return dict(n=len(values), minimum=min(values), median=median(values), maximum=max(values))


def collisions(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[getattr(row, field)].append(row)
    shared = [g for g in groups.values() if len(g) > 1]
    split = [g for g in shared if len({r.bits for r in g}) > 1]
    # Include examples where onsets coincide but the actual pulse widths differ.
    examples = []
    for group in sorted(shared, key=lambda g: (-len({r.bits for r in g}), -len(g), g[0].middle))[:3]:
        examples.append(dict(middle=[r.middle for r in group], rises=group[0].rises,
                             falls=[r.falls for r in group]))
    return dict(distinct=len(groups), shared_groups=len(shared), ambiguous=sum(map(len, shared)),
                excess=len(rows)-len(groups), pairs=sum(len(g)*(len(g)-1)//2 for g in shared),
                different_levels=len(split), examples=examples)


def describe(rows):
    # Match pulses by rank only in complete 3-to-3 records. Count deficits and
    # excesses per record, without assigning a missing pulse to a specific input.
    matched = [r for r in rows if len(r.rises) == len(r.falls) == 3]
    return dict(
        rows=len(rows), matched=len(matched), high_at_end=sum(r.bits[-1] for r in rows),
        output_counts=dict(sorted(Counter(len(r.rises) for r in rows).items())),
        losses=sum(max(0, 3-len(r.rises)) for r in rows),
        extras=sum(max(0, len(r.rises)-3) for r in rows),
        delays=[stats(r.rises[j]-r.inputs[j] for r in matched) for j in range(3)],
        widths=[stats(r.falls[j]-r.rises[j] for r in matched) for j in range(3)],
        all_widths=stats(off-on for r in rows for on, off in zip(r.rises, r.falls)),
        interval_changes=[stats((r.rises[j+1]-r.rises[j]) - (r.inputs[j+1]-r.inputs[j])
                                for r in matched) for j in range(2)],
        rises=collisions(rows, "rises"), levels=collisions(rows, "bits"))


def profile(path, gain):
    lines = {}
    for addr, rows in replay(path, gain).items():
        sections = {b: describe([row for row in rows if band(row) == b]) for b in BANDS}
        sections["all"] = describe(rows)
        lines[addr] = sections
        summary = sections["all"]
        print(f"F={gain} address={addr} n={len(rows)} losses={summary['losses']} "
              f"extras={summary['extras']} ambiguous rises={summary['rises']['ambiguous']} "
              f"levels={summary['levels']['ambiguous']} "
              f"width={summary['all_widths']} middle delay={summary['delays'][1]}")
    totals = {k: sum(line["all"][k] for line in lines.values())
              for k in ("rows", "losses", "extras", "high_at_end", "matched")}
    for field in ("rises", "levels"):
        totals[field] = {k: sum(line["all"][field][k] for line in lines.values())
                         for k in ("distinct", "shared_groups", "ambiguous", "excess", "pairs")}
    return dict(gain=gain, lines=lines, **totals)


def main(root):
    profiles = {key: profile(root/f"stem{key}.tsv", gain) for key, gain in GAINS.items()}
    n = sum(p["rows"] for p in profiles.values())
    report = dict(ok=True, checked_rows=n, checked_ticks=n*N, frequency_hz=HZ, threshold=PA,
                  profiles=profiles,
                  notes=["All times are in ticks. Falls mark the first low sample.",
                         "Losses and extras are pulse count deficits and surpluses by record.",
                         "Delays, widths by rank and interval changes use complete three-pulse rows.",
                         "Bands use the gap between input onsets. Interior means both exceed 80.",
                         "Ambiguous counts all middle ticks in non-singleton classes. Excess counts "
                         "all but one per class. Classes are local to each address and reported band."])
    with (root/"stem.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    print(f"Verified {n} native output streams, {n*N} binary samples.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
