"""Verify the reference amplitude on a one-segment branch with two synapses.

Run with an isolated NeuroModelerConsole (the CLI may update its own .ini):
    python -B Scripts/StructuralTraining/check_learner_flags.py EXE --work TEMP

Both CLI runs use new directories. Only copies of learner-51 are modified.
The files are kept so the two saved states can be inspected independently.
"""
import argparse
import copy
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


SOURCE = Path(__file__).resolve().parents[2] / "Bin/Configs/StructTrainAutoPreset/learner-51"
FILES = ("project.ini", "Interface.xml", "Model_00.xml", "Parameters_00.xml")
# UseAutoPreset, UseDiscreteStart, RefinedSynapseLock.
CASES = {
    "Plain": (0, 0, 0),
    "Refined": (0, 0, 1),
    "Auto": (1, 0, 0),
    "Both": (1, 1, 0),
    "BothRefined": (1, 1, 1),
    "Discrete": (0, 1, 0),
    "Historical": (0, 1, 0),
    "Unsupported": (0, 0, 0),
    "Rejected": (0, 0, 0),  # Enable only after installing the unsupported channel.
    "Stale": (0, 1, 0),  # A saved valid seed, unsupported model on the second load.
}
HISTORY = {"Historical": 2, "Stale": 1}
REFERENCE = 0.001


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def prepare(src, dest, first):
    dest.mkdir()
    for name in FILES:
        shutil.copyfile(src / name, dest / name)
        if not name.endswith("_00.xml"):
            continue
        tree = ET.parse(dest / name)
        models = tree.find("Model/Components")
        if first:
            prototype = models.find("Subject")
            models.remove(prototype)
            for label, flags in CASES.items():
                subject = copy.deepcopy(prototype)
                subject.tag = label
                p = subject.find("Parameters")
                for key, value in zip(("UseAutoPreset", "UseDiscreteStart", "RefinedSynapseLock"), flags):
                    option = p.find(key)
                    if option is None:
                        option = ET.SubElement(p, key, Type="bool", PType="257", IoType="17")
                    option.text = str(value)
                if label in HISTORY:
                    mode = p.find("HistoricalCompatibility")
                    if mode is None:
                        mode = ET.SubElement(p, "HistoricalCompatibility", Type="int", PType="257", IoType="17")
                    mode.text = str(HISTORY[label])
                models.append(subject)
        else:
            for label in CASES:
                subject = models.find(label)
                p = subject.find("Parameters")
                # Keep the seed calculated by the learner. Vary only the state
                # that distinguishes the legacy rule from the single-contact rule.
                require(p.findtext("DendriteLength").split()[-1] == "1", label + " calibration length")
                for key, value in (("NumSynapse", 2), ("InitialSomaPotential", REFERENCE)):
                    values = p.findtext(key).split()
                    values[-1] = str(value)
                    p.find(key).text = " ".join(values)
                if label in ("Unsupported", "Rejected", "Stale"):
                    length = p.findtext("DendriteLength").split()[0]
                    channel = subject.find(f"Components/Neuron/Components/Dendrite1_{length}/Components/ExcChannel")
                    channel.find("Parameters/UseAverageSynapsis").text = "1"
                    p.find("UseDiscreteStart").text = str(int(label != "Unsupported"))
        tree.write(dest / name, encoding="utf-8")


def simulate(exe, folder, duration):
    with (folder / "console.log").open("wb") as stream:
        subprocess.run([exe, "--config", folder / "project.ini", "--start-calc", "--calc-time",
                        duration, "--exit-after-calc", "--save-project"], cwd=folder, check=True,
                       stdout=stream, stderr=subprocess.STDOUT, timeout=180)
    models = ET.parse(folder / "Parameters_00.xml").find("Model/Components")
    return {key: models.find(key + "/Parameters") for key in CASES}


def check(initial, trained):
    amplitudes = {key: float(p.findtext("InitialSomaPotential").split()[-1]) for key, p in trained.items()}
    print("InitialSomaPotential on calibration branch", amplitudes, flush=True)
    for key, p in trained.items():
        flags = tuple(int(p.findtext(k)) for k in ("UseAutoPreset", "UseDiscreteStart", "RefinedSynapseLock"))
        require(flags == ((0, 1, 0) if key == "Rejected" else CASES[key]), key + " flags")
        require(p.findtext("DendriteLength") == initial[key].findtext("DendriteLength"), key + " lengths")
        require(p.findtext("NumSynapse").split() == initial[key].findtext("NumSynapse").split()[:-1] + ["2"],
                key + " contacts")
        require(int(p.findtext("HistoricalCompatibility")) == HISTORY.get(key, 0), key + " compatibility")
        before = initial[key].findtext("DiscreteStartInputs")
        require(bool(before) == (key in ("Discrete", "Historical", "Stale")), key + " original seed")
        if key in ("Discrete", "Historical"):
            require(p.findtext("DiscreteStartInputs") == before, key + " changed valid discrete inputs")
        else:
            require(not p.findtext("DiscreteStartInputs"), key + " retained invalid discrete inputs")
        require(bool(p.findtext("AutoPresetContacts")) == bool(flags[0]), key + " analytical seed")
    for key in ("Plain", "Auto", "Unsupported", "Stale"):
        require(amplitudes[key] > REFERENCE, key + " did not exercise the reference update")
    for key in ("Refined", "BothRefined", "Discrete", "Historical"):
        require(amplitudes[key] == REFERENCE, key + " overwrote the one-synapse reference")
    for expected, actual in (("Auto", "Both"), ("Unsupported", "Rejected")):
        require(math.isclose(amplitudes[actual], amplitudes[expected], rel_tol=1e-12),
                f"{actual} differs from {expected} after skipping the discrete calculation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("console", type=Path)
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    exe = args.console.resolve(strict=True)
    if args.work:
        args.work.mkdir(exist_ok=True, parents=True)
    root = Path(tempfile.mkdtemp(prefix="learner-flags-", dir=args.work)).resolve()
    print(root, flush=True)
    seed, trial = root / "seed", root / "trial"
    prepare(SOURCE, seed, first=True)
    initial = simulate(exe, seed, "0.001")
    prepare(seed, trial, first=False)
    # First input at 0.2 s, calibration pulse at 0.3 s, first iteration ends after 0.66 s.
    trained = simulate(exe, trial, "0.5")
    check(initial, trained)
    print("PASS")


if __name__ == "__main__":
    main()
