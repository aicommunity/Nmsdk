import os
from pathlib import Path

from check import run, work
from variant import source


def traced():
    s = source("NNeuronLearner")
    point = "SomaNeuronAmplitude(0, 0) += soma->SumPotential(0, 0);\n  }"
    assert s.count(point) == 1
    return "#include <fstream>\n#include <iomanip>\n#include <cstdlib>\n" + s.replace(
        point, point + "\n" + Path(__file__).with_name("wave.inc").read_text("utf8")
    )


def sample(label):
    path = work / "waves" / label
    path.mkdir(parents=True, exist_ok=True)
    os.environ["IRIS_WAVE"] = str(path)
    print(run(label, "trace", 0.68, save=False, src=work / "subset")["stages"])
