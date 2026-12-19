"""Isolate the grid phase at the generator, then cross-check with unmodified binaries."""

import argparse
import shutil
import xml.etree.ElementTree as ET

from check import work
from cold_panel import execute, limits, params, prepare, xmls
from cold_probe import instrument
from training_build import patch
from variant import compile_units, source


def compile_phase():
    # Simulate a reset at a different absolute clock time for the five
    # generator comparisons ONLY. Learning, peak timestamps and dynamics
    # continue to use local model time. A zero-offset trace is the control.
    generator = source("NPulseGenerator")
    generator = patch(
        generator,
        "if(replayOrigin_) ResetTime = TransitTime();",
        "ResetTime = TransitTime();",
    )
    generator = patch(
        generator,
        "if(!replayOrigin_ || clock.GetTime()<replayOrigin_) return clock.GetDoubleTime();",
        r"""if(!replayOrigin_ || clock.GetTime()<replayOrigin_) {
        static const auto offset = std::stoull(std::getenv("IRIS_CLOCK_US"));
        return (clock.GetTime()+offset)/1000000.0;
    }""",
    )
    generator = patch(
        generator,
        " return CalculateTransitAt(TransitTime(),0.);",
        r"""
 const bool low = Output()(0,0)==0;
 const bool ok=CalculateTransitAt(TransitTime(),0.);
 if(low && Output()(0,0)!=0 && std::getenv("IRIS_FRONT_TRACE")) {
    static std::ofstream out(std::getenv("IRIS_FRONT_TRACE"));
    out<<std::setprecision(17)<<Environment->GetTime().GetTime()<<","<<GetName()
       <<","<<ResetTime<<","<<TransitTime()<<","<<Delay.GetData()<<std::endl;
 }
 return ok;""",
    )
    compile_units(
        "phase",
        {
            "NNeuronLearner": instrument(),
            "NPulseGenerator": "#include <cstdlib>\n#include <fstream>\n#include <iomanip>\n"
            + generator,
        },
    )


def clockname(key, tick):
    return (
        f"{key}-historical-clock{tick // 2000}"
        if tick % 2000 == 0
        else f"{key}-historical-tick{tick}"
    )


def clockrun(key, tick):
    original = work / "inputs" / (key + "-historical")
    if not original.exists():
        original = prepare(key, 2)
    name = clockname(key, tick)
    folder = work / "inputs" / name
    shutil.copytree(original, folder, dirs_exist_ok=True)
    env = {
        "IRIS_CLOCK_US": str(tick * 500),
        "IRIS_FRONT_TRACE": str(work / "out/phase" / name / "fronts.csv"),
    }
    execute(("phase", key, 2, folder, limits[key]), extra=env)


def replay(worker_count):
    from concurrent.futures import ThreadPoolExecutor

    from cold_archive import clocks, series

    # Conditional reconstruction. Keep the 128 s probe for the alternate
    # 129 record. Other rows share one process per unique input and phase.
    samples = sorted({(r["key"], clocks(r, True)) for r in series()})
    with ThreadPoolExecutor(worker_count) as pool:
        jobs = [pool.submit(clockrun, k, t) for k, t in samples if k != "129" and t]
        for j in jobs:
            j.result()


def launch():
    for offset in (128, 0):
        clockrun("129", offset * 2000)
    # An independent check, without the clock probe. A common shift of
    # 0.49 ms moves all four informative fronts by one sample, the
    # calibration front by zero. No edits to InputPattern.
    shifted("129", "delay", "0.10049")
    # Keep the membrane and structural parameters fixed, but let the
    # channels settle for 250 ms longer before presenting pattern 37.
    shifted("37", "settled", "0.35")


def shifted(key, tag, delay):
    original = prepare(key, 2)
    folder = work / "inputs" / (original.name + "-" + tag)
    shutil.copytree(original, folder, dirs_exist_ok=True)
    for file in xmls:
        tree = ET.parse(folder / file)
        tree.find(params + "/Delay").text = delay
        tree.write(folder / file, encoding="utf-8")
    for label in ("head", "panel"):
        execute((label, key, 2, folder, limits[key]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--replay", type=int, metavar="WORKERS")
    args = parser.parse_args()
    if args.build:
        compile_phase()
    if args.replay:
        replay(args.replay)
    else:
        launch()
