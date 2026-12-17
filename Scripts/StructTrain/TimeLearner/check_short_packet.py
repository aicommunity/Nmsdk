"""Run on a compute host with python -m Scripts.StructTrain.TimeLearner.check_short_packet <console>."""
import argparse
import json
import subprocess
from pathlib import Path

from . import development_cycle as cycle


def check(console):
    def invoke(arg, expected=0):
        proc = subprocess.run([console, "--timelearner-short", arg], capture_output=True, timeout=90)
        if proc.returncode != expected:
            raise RuntimeError(arg, proc.returncode, proc.stderr)
        if not expected:
            return json.loads(proc.stdout)

    for ticks in ((20, 210, 461, 520), (20, 282, 446, 520), (20, 187, 353, 520),
                  (20, 94, 258, 520), (20, 372, 446, 520)):
        packet = ",".join(map(str, ticks))
        stem = invoke("stem," + packet)["request"]
        old = cycle.axonal(ticks, 2.1598832842500046, .019279869369902336)
        assert stem["delays"] == old["delays"]
        assert abs(stem["threshold"] - old["threshold"]) < 1e-13
        assert abs(stem["turn_on"] - old["turn_on"]) < 1e-13
        result = invoke("branch," + packet)
        req = result["request"]
        assert result["isolated_timing_ok"] == (abs(result["isolated_offset_ticks"]) <= 2)
        assert tuple(req["ticks"]) == ticks
        layout = cycle.region.Layout(req["length"], req["site"], req["resistance"],
                                     req["middle_scale"] - 1, req["distal_scale"] - 1)
        for i, sample in enumerate(cycle.panel(ticks)):
            y = cycle.region._trace((layout, sample, False, False), shared="tip" not in req,
                                    tip=req.get("tip"), tip_resistance=req.get("shared_resistance", 86000000),
                                    middle_contacts=req.get("middle_contacts", 2))[0]
            first = next((k for k, x in enumerate(y) if x >= req["threshold"]), None)
            assert (first is None) if i else (first is not None and first >= 520)
    assert invoke("calibrate,0.1,0.3" + ",0.2"*16) == {"threshold": .25}
    for bad in ("calibrate,0.3,0.3" + ",0.2"*16, "calibrate,0.1,0.3" + ",0.2"*15,
                "stem,20,59,200,520", "branch,20,100,170,521", "bad,20,100,170,520"):
        invoke(bad, 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("console", type=Path)
    check(parser.parse_args().console.resolve())

