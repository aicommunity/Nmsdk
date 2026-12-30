"""Independent measurements for Fig5.dat and binary64-le trace.bin, using only the standard library.

Use analyse(raw_bytes, (first_height, second_height)) for a single trace.
Without expected heights, the two levels are measured at the rising edges.
Only read_archive() handles the Qt-compressed publication reference.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import struct
import zlib


HZ, COUNT = 8000, 3200
DT, CLOCK_TOL = 1 / HZ, 1e-12  # seconds
ROW = struct.Struct("<9d")
SIZE = COUNT * ROW.size
MODELS = {"CSNM": 2, "IaF": 5}
COLUMNS = ["t0", "t1", *(f"{m}.Output[{j}]" for m in MODELS for j in range(3)), "PGenerator.Output"]
WINDOWS = ((105, 200), (305, 400))
DAT_SHA = "e7df9ac4ae9dc050b42a0226b72cf6d489fe98877ef28bfdeae2ee68aaee928f"
RAW_SHA = "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e"
HEIGHTS = {"A": (.75, .5), "B": (.75, .5), "C": (.25, .5), "D": (1., .5), "E": (1., 1.)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode_dat(payload):
    require(len(payload) > 4 and int.from_bytes(payload[:4], "big") == SIZE, "Fig5.dat size header")
    stream = zlib.decompressobj()
    try:
        raw = stream.decompress(payload[4:], SIZE + 1)
    except zlib.error as exc:
        raise ValueError("Invalid Fig5.dat zlib stream") from exc
    require(stream.eof and not stream.unused_data and not stream.unconsumed_tail and len(raw) == SIZE,
            "Incomplete or excessive Fig5.dat stream")
    return raw


def read_archive(path):
    payload = Path(path).read_bytes()
    raw = decode_dat(payload)
    require(sha256(payload).hexdigest() == DAT_SHA and sha256(raw).hexdigest() == RAW_SHA,
            "Publication reference changed")
    return raw


def peak(rows, column, window):
    # t1 is sampled at the end of the tick. Use integer bounds after checking
    # both time columns, so roundoff cannot exclude either endpoint.
    start, end = window
    indices = range(start * HZ // 1000 - 1, end * HZ // 1000)
    tick = max(indices, key=lambda i: rows[i][column])  # first equal maximum
    return dict(tick=tick, t1_ms=(tick + 1) * 1000 / HZ, potential=rows[tick][column])


def analyse(raw, heights=None):
    """Measure potentials and first recorded discharge per tick. No discharge is required."""
    require(len(raw) == SIZE, f"Expected {COUNT} rows of {ROW.size} bytes")
    rows = list(ROW.iter_unpack(raw))
    if heights is None:
        heights = rows[800][8], rows[2400][8]
    require(len(heights) == 2 and all(type(h) in (float, int) and 0 <= h <= 1 for h in heights),
            "Expected two finite Fig5 input levels in [0,1]")
    events = {m: [] for m in MODELS}
    for tick, row in enumerate(rows):
        require(all(math.isfinite(x) for x in row), f"Nonfinite sample at tick {tick}")
        for j in (0, 1):
            require(abs(row[j] - (tick + j) / HZ) <= CLOCK_TOL, f"Bad t{j} at tick {tick}")
        expected = heights[0] if 800 <= tick < 808 else heights[1] if 2400 <= tick < 2408 else 0
        require(row[8] == expected, f"PGenerator.Output at tick {tick}: expected {expected}, observed {row[8]}")
        for name, col in MODELS.items():
            marker, offset = row[col + 1:col + 3]
            # NArticleNeuron publishes -1 only for absence. Article2022::step
            # can locate a crossing exactly at the right boundary of the step.
            require((marker == 0 and offset == -1) or (marker == 1 and 0 <= offset <= DT),
                    f"{name} marker/offset at tick {tick}: {marker}, {offset}")
            if marker == 1:
                # The event belongs to the interval in which its time falls,
                # independently of the recovery window used for the potential.
                boundary = tick + int(offset == DT)
                segment = 0 if boundary < 800 else 1 if boundary < 2400 else 2
                events[name].append(dict(tick=tick, offset_ms=offset * 1000, time_ms=(row[0] + offset) * 1000,
                                         segment=segment))
    pulses, maxima = [], []
    for index, (start, window) in enumerate(zip((800, 2400), WINDOWS), 1):
        height = rows[start][8]
        pulses.append(dict(tick=start, start_ms=start * 1000 / HZ, height=height,
                           end_ms=(start + 8) * 1000 / HZ if height else None,
                           duration_ms=8 * 1000 / HZ if height else 0.,
                           discharges_ms={m: [e["time_ms"] for e in events[m] if e["segment"] == index]
                                          for m in MODELS}))
        values = {m: peak(rows, col, window) for m, col in MODELS.items()}
        maxima.append(dict(window_ms=list(window), **values,
                           delta_IaF_minus_CSNM_ms=values["IaF"]["t1_ms"] - values["CSNM"]["t1_ms"]))
    return dict(traceSha256=sha256(raw).hexdigest(), pulses=pulses, maxima=maxima, discharges=events)


def check_reference(result):
    for name, ticks, spikes in (("CSNM", [913, 2513], [(817, 102.180593712721), (2417, 302.1804257827461)]),
                                ("IaF", [924, 2524], [(820, 102.52247006841934), (2420, 302.5222595089581)])):
        require([(w[name]["tick"], w[name]["t1_ms"]) for w in result["maxima"]] ==
                [(i, (i + 1) * 1000 / HZ) for i in ticks], f"Wrong {name} recovery marks")
        observed = result["discharges"][name]
        require(len(observed) == len(spikes) and all(e["tick"] == i and abs(e["time_ms"] - t) <= 1e-9
                for e, (i, t) in zip(observed, spikes)), f"Wrong {name} discharge times")


def compare_archive(reference, actual):
    """Use the portal's per-column tolerances for two complete, independently validated matrices."""
    require(len(reference) == len(actual) == SIZE, "Incomplete comparison")
    for tick, (a, b) in enumerate(zip(ROW.iter_unpack(reference), ROW.iter_unpack(actual))):
        for j, (x, y) in enumerate(zip(a, b)):
            if not abs(x - y) <= (0 if j in (3, 6, 8) else 1e-12):
                return dict(tick=tick, column=COLUMNS[j], archive=x, observed=y)
    return None


def read_json(path):
    return json.loads(path.read_bytes())


def check_events(name, changes, repeated):
    # Independent model-order expectation. B lacks the equal write at 802,
    # and E changes a parameter only after the second rising edge.
    plans = {"A": [(800, .25), (800, .75), (801, .5), (802, .5)],
             "B": [(800, .25), (800, .75), (801, .5)], "C": [(800, .25), (801, .5), (802, .5)],
             "D": [(2400, .5)], "E": [(2401, .5)]}
    require(len(changes) == len(plans[name]), f"{name}: wrong event count")
    previous, last = 1, None
    for event, (tick, level) in zip(changes, plans[name]):
        require(event["completedTicks"] == str(tick) and event["order"] == str(int(tick == last))
                and event["previous"] == previous and event["accepted"] == level
                and event["modelTimeSeconds"] == tick / HZ and event["actor"] == ("replay" if repeated else "browser")
                and event["target"] == dict(object="PGenerator", parameter="Amplitude", unit="1"),
                f"{name}: wrong assignment at tick {tick}")
        previous, last = level, tick


def pair_trace(folder, name, info, primary, seen):
    key = info["id"]
    require(isinstance(key, str) and re.fullmatch(r"[1-9][0-9]{0,19}", key) and int(key) < 2**64 and key not in seen,
            f"{name}: invalid or duplicate run ID")
    seen.add(key)
    root = folder / "runs" / key
    raw = (root / "output/trace.bin").read_bytes()
    manifest = (root / "output/manifest.json").read_bytes()
    receipt = (root / "receipt.json").read_bytes()
    meta, record = json.loads(manifest), json.loads(receipt)
    require(sha256(raw).hexdigest() == meta["traceSha256"] == info["traceSha256"] and
            sha256(receipt).hexdigest() == info["receiptSha256"] and
            sha256(manifest).hexdigest() == record["result"]["artifactSha256"], f"{name}: archive digest")
    require(meta["columns"] == COLUMNS and meta["ticks"] == COUNT and meta["frequencyHz"] == HZ and
            meta["encoding"] == "binary64-le" and record["result"]["outcome"] == "completed" and
            meta["runId"] == record["run"]["runId"] == key and record["changes"] == info["changes"],
            f"{name}: inconsistent result")
    check_events(name, record["changes"], primary is not None)
    if primary is None:
        require("replayOf" not in record["run"], f"{name}: expected primary")
    else:
        require(record["run"]["replayOf"] == info["replayOf"] == primary["id"] and
                info["originalReceiptSha256"] == primary["receiptSha256"] and info["comparison"] == "match"
                and meta["matches"] is True, f"{name}: incorrect replay reference")
        require(record["changes"] == [dict(e, actor="replay", runId=key) for e in primary["changes"]],
                f"{name}: replay changed an assignment or its ordinal")
    return raw


def verify(archive, pairs, fixed):
    reference = read_archive(archive)
    source = analyse(reference, (1, 1))
    check_reference(source)
    fixed_bytes = Path(fixed).read_bytes()
    standard = analyse(fixed_bytes, (1, 1))
    diff = compare_archive(reference, fixed_bytes)
    require(diff is None, f"Fixed calculation differs from publication: {diff}")
    folder = Path(pairs)
    report = read_json(folder / "fig5-pairs.json")
    require(report["version"] == 1 and report["status"] == "passed" and set(report["cases"]) == set(HEIGHTS),
            "Expected all five verified Fig5 pairs")
    results, seen = {}, set()
    for name, heights in HEIGHTS.items():
        case = report["cases"][name]
        primary = pair_trace(folder, name, case["primary"], None, seen)
        replay = pair_trace(folder, name, case["replay"], case["primary"], seen)
        first, second = analyse(primary, heights), analyse(replay, heights)
        require(primary == replay, f"{name}: replay changed the recorded matrix")
        diff = compare_archive(reference, primary)
        require((diff is None) == (name == "E") and all(case[k]["matchesArchive"] is (diff is None)
                for k in ("primary", "replay")), f"{name}: misleading publication comparison")
        first["id"], second["id"] = case["primary"]["id"], case["replay"]["id"]
        results[name] = dict(primary=first, replay=second, firstArchiveDifference=diff)
    require(results["A"]["primary"]["traceSha256"] == results["B"]["primary"]["traceSha256"],
            "Omitting a redundant assignment changed the numbers")
    return dict(version=1, status="passed", rows=COUNT, columns=COLUMNS, hz=HZ, timeUnit="ms",
                segments_ms=["[0,100)", "[100,300)", "[300,400]"], archive=source, fixed=standard, cases=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("archive", "pairs", "fixed", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.archive, args.pairs, args.fixed)
    text = json.dumps(report, indent=2, allow_nan=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        file.write(text + "\n")
    print(f"Verified the archive, fixed run and {len(report['cases'])} Fig5 pairs.")


if __name__ == "__main__":
    main()
