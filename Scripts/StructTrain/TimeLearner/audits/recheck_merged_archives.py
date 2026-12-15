"""Read the six closed short20k searches or the 257 P8 Test25 rows.

Run on the archive host with Python 3.10+ and the study's trusted SDK on
sys.path for the native package decoder. Neither mode runs a model. These
are post hoc checks, not new observations, controller replay or training.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def grid_bounds(measurement, stimuli):
    """Use actual event and plateau indices. Float times are only witnesses."""
    peak = measurement["actual_peak"]
    zero = stimuli[0]["frame_index"]
    require(type(zero) is int and zero >= 0, "missing origin index")
    require(stimuli[0]["time"] == measurement["actual_origin_time"], "origin")
    bounds = []
    for sample, stamp, delta in (("first_sample", "time", "arrival"),
                                 ("last_sample", "plateau_end", "plateau_end")):
        require(type(peak[sample]) is int, "invalid plateau index")
        offset = peak[sample] - zero
        require(peak[stamp] - stimuli[0]["time"] == measurement[delta], "peak time")
        # This is the archived 20 kHz witness consistency check only.
        require(abs(offset / 20000 - measurement[delta]) < 1e-10, "grid mismatch")
        bounds.append(offset)
    require(0 <= bounds[0] <= bounds[1], "reversed plateau")
    return bounds


def score_pair(candidate, records, references, tolerances):
    def observation(anchor):
        prefix = "anchor_" if anchor else ""
        key = candidate["anchor_group_id" if anchor else "measurement_group_id"]
        record = records[key]
        request = record["logical_request"]
        require(record["complete_group"] and record["consumed"] and
                record["purpose"] == "search" and len(record["raw_trials"]) == 6,
                "partial group")
        require(request["base_model_revision"] == candidate["model_revision"] and
                request["model_epoch"] == candidate["model_epoch"] and
                request["trial_id"] == candidate[prefix + "trial_id"], "candidate binding")
        require(request["input_index"] == (3 if anchor else candidate["input_index"]),
                "input binding")
        stimuli = record["raw_trials"][0]["actual_stimuli"]
        require([(v["id"], v["frame_index"]) for v in stimuli] ==
                list(zip(("pulse0", "pulse1", "pulse2", "pulse3"), (20, 100, 270, 520))),
                "unexpected short20k input")
        m = record["measurement"]
        require(m["semantic_proof_id"] == candidate[prefix + "semantic_proof_id"]
                and m["actual_peak"] == record["selection"]["geometry"]["measured_maximum"],
                "measurement binding")
        spec = record["raw_trials"][0]["actual_specification"]
        require(spec["stimulus_profile"]["frequency_hz"] == 20000 and
                spec["maximum_sample_gap"] == 1 / 20000, "wrong study grid")
        peak = m["actual_peak"]
        witness = dict(origin=stimuli[0]["frame_index"], first=peak["first_sample"],
                       last=peak["last_sample"], frequency_hz=20000,
                       arrival=m["arrival"], plateau_end=m["plateau_end"])
        return grid_bounds(m, stimuli), m, witness

    (a, b), x, measured = observation(False)
    (c, d), y, anchor = observation(True)
    seconds = (x["arrival"] - y["plateau_end"], x["plateau_end"] - y["arrival"])
    require(seconds == (candidate["timing_low"], candidate["timing_high"]), "time residuals")
    limit = Fraction(str(tolerances["sync"])) * 20000
    require(limit == 2, "wrong study tolerance")
    previous = max(map(abs, seconds)) <= tolerances["sync"]
    require(candidate["within_timing"] is previous, "archived time verdict")
    ticks = [a - d, b - c]
    ref = references[candidate["input_index"]]
    require(ref > 0, "nonpositive reference")
    residual = x["raw_potential"] - ref
    passed = abs(residual) <= (tolerances["amplitude_absolute"]
                               + ref * tolerances["amplitude_relative"])
    require(candidate["amplitude_residual"] == residual and
            candidate["within_amplitude"] is passed, "amplitude mismatch")
    return dict(path=candidate["input_index"] + 1,
                lengths=[x["length"] for x in candidate["full_parameters"]],
                measured=measured, anchor=anchor, sync=tolerances["sync"],
                ticks=ticks, prior=previous, grid=max(map(abs, ticks)) <= limit,
                amplitude_pass=passed, amplitude_percent=100 * residual / ref)


def read_job(directory):
    from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
    from Scripts.StructTrain.TimeLearner.native_evidence import load

    root = directory / directory.name
    native = root / "case/train-native"
    meta = load(native / "execution.json")
    item, = (i for i in meta["artifacts"] if i["path"] == "train_stopped_summary.json")
    raw = (native / item["path"]).read_bytes()
    require(len(raw) == item["bytes"] and hashlib.sha256(raw).hexdigest() == item["sha256"],
            "unverified summary")
    summary = json.loads(raw)["historical_summary"]
    result = load(root / "result.json")
    with artifact_scope(native):
        require(meta["package_path"] == "train_stopped_state.json", "unexpected package")
        package = load(native / meta["package_path"])
        require(package["sha256"] == result["source_state_sha256"] and
                package["model_revision"] == result["actual_model_revision"],
                "package identity")
        rows = package["historical_state"]["measurement_archive"]["records"]
        ix = {r["group_id"]: r for r in rows}
        require(len(ix) == len(rows), "duplicate group")
        refs = {r["input_id"]: r["raw_potential"] for r in summary["references"]}
        require(len(refs) == len(summary["references"]) == 4, "reference roster")
        ordered = [refs[f"input{i}"] for i in range(4)]
        pairs = [score_pair(c, ix, ordered, summary["tolerances"])
                 for c in summary["candidates"]]
    require(len(pairs) == (8 if "-branch-" in directory.name else 4), "incomplete trajectory")
    return dict(job=directory.name, package_sha256=package["sha256"],
                summary_sha256=item["sha256"], pairs=pairs)


def dendrite(base, workers):
    jobs = [base / f"short20k-search-{family}-{variant}-20261212-a1"
            for family in ("branch", "classic") for variant in ("f", "f1", "f5")]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(read_job, jobs))
    return dict(jobs=results, changes=sum(p["prior"] != p["grid"]
                for job in results for p in job["pairs"]))


def axon(reviews):
    source = (reviews / "p8-final860-01/Sources"
              / "p8-whole-Evaluation527-reading-01-independent-reading.json")
    timing = reviews / "p8-fp-timing853-scientific-01/Tables/timing.csv"
    raw, timing_raw = source.read_bytes(), timing.read_bytes()
    evaluation = json.loads(raw)
    rows = [r for r in evaluation["rows"]["R01"] if r["phase"] == "IndependentTest"]
    table = list(csv.DictReader(timing_raw.decode("utf-8-sig").splitlines()))
    require(evaluation["complete"] and len(rows) == len(table) == 257, "missing window")
    stats = Counter()
    selected, tn_spans = [], []
    repeated = 0
    for i, (row, t) in enumerate(zip(rows, table, strict=True)):
        require(i == row["ordinal"] == int(t["ordinal"]) and
                row["sample_id"] == t["sample_id"] and
                row["threshold"] == float(t["threshold"]) == rows[0]["threshold"] and
                row["label"] == ("target" if i == 0 else "foil"), "window binding")
        counts = row["terminal_packet_counts"]
        spikes = row["native_spike_onset_ticks"]
        require(counts == json.loads(t["terminal_counts"]) and len(counts) == 4 and
                spikes == json.loads(t["native_neuron_onset_ticks"]), "event mismatch")
        quartet = json.loads(t["quartet"])
        require(len(quartet) == 4, "missing terminal")
        span = max(quartet) - min(quartet)
        require(span == int(t["span"]), "timing mismatch")
        inputs = json.loads(t["source_ticks"])
        require(len(inputs) == 4 and inputs == sorted(set(inputs)), "input order")
        if i == 0:
            require(inputs == [11, 428, 469, 511], "P8 target")
            outcome = "TP" if any(inputs[-1] <= s <= 30000 for s in spikes) else "FN"
        else:
            outcome = "FP" if spikes else "TN"
        require(outcome == row["classification"] == t["classification"], "classification")
        require(min(counts) >= 4, "missing event")
        stats[outcome + ("_extra" if max(counts) > 4 else "_four")] += 1
        repeated += len(spikes) > 1
        if outcome == "TN":
            tn_spans.append(span)
        if i in (0, 19, 59, 122):
            selected.append(dict(ordinal=i, classification=outcome, span=span,
                                 counts=counts, spikes=spikes, input=inputs, quartet=quartet))
    return dict(inputs={source.name: hashlib.sha256(raw).hexdigest(),
                        timing.name: hashlib.sha256(timing_raw).hexdigest()},
                stats=stats, selected=selected, min_tn=min(tn_spans), repeated=repeated)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_subparsers(dest="mode", required=True)
    d = mode.add_parser("dendrite")
    d.add_argument("archive", type=Path, help="restored short20k-search-archive-bridge directory")
    d.add_argument("--workers", type=int, default=2, choices=(1, 2))
    a = mode.add_parser("axon")
    a.add_argument("reviews", type=Path, help="AxoneTimeLearner data Reviews directory")
    args = parser.parse_args()
    result = (dendrite(args.archive, args.workers) if args.mode == "dendrite"
              else axon(args.reviews))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
