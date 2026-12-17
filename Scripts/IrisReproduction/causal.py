"""Surgical 2 x 2 test. All edited translation units live only in the build tree."""

import os
from pathlib import Path
from trace import sample, traced

from check import getexe, work
from record import recording
from variant import compile_units, source


def changes(pulse, rdk):
    units = {}
    if not pulse:
        text = source("NPulseMembrane")
        assert text.count(" initMembraneChildren(*this);") == 2
        units["NPulseMembrane"] = text.replace(" initMembraneChildren(*this);", "")
    if not rdk:
        text = Path("Rdk/Core/Engine/UContainer.cpp").read_text("utf-8-sig")
        assert text.count("target->UnInit();") == 1
        units["UContainer"] = text.replace("target->UnInit();", "")
    return units


if __name__ == "__main__":
    getexe("head")
    for name, p, r in [
        ("init", False, True),
        ("keepInit", True, False),
        ("init_uninit", False, False),
    ]:
        compile_units(name, changes(p, r))
        recording(name, "fan-clean", 0.005)
    compile_units("trace-modern", {"NNeuronLearner": traced()})
    sample("trace-modern")
    label = "init_uninit_trace-modern"
    compile_units(label, dict(changes(False, False), NNeuronLearner=traced()))
    folder = work / "waves" / label
    folder.mkdir(parents=True, exist_ok=True)
    os.environ["IRIS_WAVE"] = str(folder)
    recording(label, "fan-clean", 0.005)
