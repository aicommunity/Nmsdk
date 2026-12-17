"""Exercise the standard console path on a compute host, without the test runner."""
import argparse
import csv
import json
import subprocess
from pathlib import Path


def check(console, directory, method):
    directory.mkdir()
    ticks = [20, 178, 432, 520] if method == "branch" else [20, 210, 461, 520]

    def run(name, job, reject=False):
        source, out = directory / (name + ".json"), directory / name
        source.write_text(json.dumps(job, allow_nan=False), encoding="utf-8")
        cmd = [console, "--app-ini", console.with_suffix(".ini"),
               "--timelearner-packet-job", source, "--timelearner-output", out]
        proc = subprocess.run(cmd, cwd=console.parent, capture_output=True, timeout=2700)
        if proc.returncode != (2 if reject else 0):
            raise RuntimeError(name, proc.stderr[-1000:])
        return out

    def read(path):
        return json.loads(path.read_bytes())

    run("invalid", dict(operation=method, ticks=[20, 90, 100, 520]), True)
    fitted = run("train", dict(operation=method, ticks=ticks))
    if method == "branch":
        fit = read(fitted / "fit.json")
        assert fit["isolated_timing_ok"] and abs(fit["isolated_amplitude_error"]) <= 1e-5
        assert len(read(fitted / "iterations.json")["iterations"]) <= 14
        model = read(fitted / "candidate.json")
        freeze = dict(model=read(fitted / "recognition.json"), threshold=model["threshold"])
    else:
        model = read(fitted / "model.json")
        assert model["request"]["delays"] == [553, 363, 113, 40]
        freeze = dict(ticks=ticks, threshold=model["request"]["threshold"])
    restored = run("freeze", dict(operation=method+"-freeze", **freeze))
    assert read(restored / "model.json") == model
    trial = run("evaluate", dict(operation=method+"-evaluate", ticks=ticks, model=model))
    if method == "branch":
        record = read(trial / "trial-0.json")
        assert record["complete"] and record["valid"] and not record["censored"]
        assert record["model_before"] == record["model_after"] == model["model_revision"]
        assert len(record["samples"]) == 30001
        assert [round(t*20000) for t in record["stimulus_times"]] == ticks
        spikes = [round(t*20000) for t in record["spike_times"]]
    else:
        assert read(trial / "model.json") == model
        with (trial / "trace.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 30001
        spikes = [i for i in range(1, len(rows))
                  if float(rows[i]["output"]) > float(rows[i-1]["output"])]
        assert spikes == [645]
    assert len(spikes) == 1 and spikes[0] >= ticks[-1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("console", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("method", choices=("branch", "stem"))
    args = parser.parse_args()
    check(args.console.resolve(), args.directory.resolve(), args.method)
