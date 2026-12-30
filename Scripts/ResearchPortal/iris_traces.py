"""Read a completed eremenko-portal scenario and check the recorded Iris2022 signals offline."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import zlib

if __package__:
    from . import iris_protocol as iris
else:
    import iris_protocol as iris


HZ = 2000
WINDOW = 1333
# NNeuronLearner::PatternRecognition sets Outputs[0] when LTZone.Output(0,0) > 0.001
# at least once. StructuralTrainingSession::tickHistorical records the learner's
# output. Check that the same rule on this recorded signal predicts every bit.
# This is a readout criterion, distinct from the neuron's threshold (0.0115).
READOUT = 0.001
# ExperimentArchive.cpp, serializeTrace, traceVersion=2, QDataStream Qt_5_12.
# time, sum, output, then seven counted vectors. Historical Iris supplies five
# sources, five dendrites, five somas and four empty vectors, in that order.
SIZE = struct.Struct(">I")
FRAME = struct.Struct(">dddI5dI5dI5d4I")


def block(stream, ticks, label, *, packed):
    """Read one bounded window, including all nested Qt length prefixes."""
    def read(n):
        data = stream.read(n)
        iris.require(len(data) == n, f"{label}: truncated trace")
        return data

    width = ticks * FRAME.size
    if not packed:
        iris.require(SIZE.unpack(read(4))[0] == ticks, f"{label}: expected {ticks} ticks")
        return read(width)
    # QByteArray length, qCompress original size, zlib stream, sample count.
    length = SIZE.unpack(read(4))[0]
    iris.require(4 < length <= width + 1024, f"{label}: invalid compressed length")
    iris.require(SIZE.unpack(read(4))[0] == width + 4, f"{label}: wrong uncompressed length")
    decoder = zlib.decompressobj()
    try:
        data = decoder.decompress(read(length - 4), width + 5)
    except zlib.error as exc:
        raise ValueError(f"{label}: corrupt compressed trace") from exc
    iris.require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
                 and len(data) == width + 4, f"{label}: incomplete or extra compressed data")
    iris.require(SIZE.unpack_from(data)[0] == ticks, f"{label}: expected {ticks} ticks")
    return memoryview(data)[4:]


def signal(data, label, edges, *, transition=0, training=None):
    """Validate a trace and reconstruct its decision. Edges use units of 0.1 ms."""
    pulses = [[] for _ in edges]
    peaks, times = [0.0]*5, [0.0]*5
    response = 0
    for tick, row in enumerate(FRAME.iter_unpack(data)):
        if not (row[3] == row[9] == row[15] == 5 and row[21:] == (0, 0, 0, 0)):
            raise ValueError(f"{label} tick {tick}: invalid vector lengths")
        if not all(map(math.isfinite, row)):
            raise ValueError(f"{label} tick {tick}: nonfinite sample")
        if abs(row[0] - tick / HZ) > 1e-8:
            raise ValueError(f"{label} tick {tick}: wrong local time")
        if abs(row[1] - sum(row[16:21])) > 1e-8:
            raise ValueError(f"{label} tick {tick}: soma sum mismatch")
        for i, value in enumerate(row[4:9]):
            if value:
                if value != 1 or len(pulses[i]) >= 2:
                    raise ValueError(f"{label} tick {tick}: wrong input pulse {i+1}")
                pulses[i].append(tick)
        # LearningAdditionalPattern_1_4 switches mode on the transition tick.
        # PatternRecognition clears Outputs[0] and starts sampling one tick later.
        if tick >= transition and row[2] > READOUT:
            response = 1
        if training is not None:
            for i, value in enumerate(row[16:21]):
                if value > peaks[i]:
                    peaks[i], times[i] = value, row[0]
    for i, (pulse, edge) in enumerate(zip(pulses, edges), 1):
        # A 1 ms pulse spans two ticks. A boundary exactly on the grid
        # may be sampled at that tick or the next, depending on floating time.
        iris.require(len(pulse) == 2 and pulse[1] == pulse[0] + 1
                     and 0 <= (pulse[0] - transition)*5 - edge <= 5,
                     f"{label}: input {i} timing or width")
    if training is not None:
        for key, actual in (("peaks", peaks), ("times", times)):
            saved = training[key]
            iris.require(isinstance(saved, list) and len(saved) == 5 and
                         all(type(y) in (float, int) and abs(x-y) <= 1e-8 for x, y in zip(actual, saved)),
                         f"{label}: wrong soma {key}")
    return response


def check_streams(training, answers, edges, history, stages, control):
    clock = iteration = decisions = positive = 0
    for stage, record in enumerate(stages, 1):
        while iteration < 22 + 5 * stage:
            label = f"training {iteration+1}"
            saved, expected = history[iteration], control["training"][iteration]
            # First train on row 51, then present row 61 five times per stage.
            signal(block(training, WINDOW, label, packed=False), label,
                   edges[50 if iteration < 22 else 60], training=saved)
            clock += WINDOW
            iris.structure(dict(D=saved["graph"]["lengths"], S=saved["graph"]["synapses"]), label)
            iris.fields(saved["graph"], label, lengths=expected["D"], synapses=expected["S"])
            iris.require(abs(saved["seconds"] - clock/HZ) <= 1e-8 and expected["time"] == clock/HZ,
                         f"{label}: wrong absolute time")
            iteration += 1
        for index, bit in enumerate(record["bits"]):
            # The first response includes the transition from training to testing.
            extra = int(index == 0)
            label = f"stage {stage} row {index+1}"
            trace = block(answers, WINDOW + extra, label, packed=True)
            observed = signal(trace, label, edges[index], transition=extra)
            iris.require(observed == bit, f"{label}: expected {bit}, signal gives {observed}")
            clock += WINDOW + extra
            decisions += 1
            positive += observed
    iris.require(not training.read(1) and not answers.read(1), "Trailing data in trace files")
    iris.require((iteration, decisions, clock) == (92, 2100, 2921950), "Incomplete Iris2022 clock")
    return dict(trainingSteps=iteration, decisions=decisions, positive=positive, ticks=clock,
                trainingTicks=iteration*WINDOW, trainingSeconds=iteration*WINDOW/HZ,
                modelSeconds=clock/HZ, frequencyHz=HZ, trainingWindowTicks=WINDOW,
                firstResponseTicks=WINDOW+1, otherResponseTicks=WINDOW, readoutThreshold=READOUT,
                inputPulses=(iteration+decisions)*5)


def check_reports(folder, reference):
    """Reopened reports must identify the same run and carry the same bytes."""
    progress = iris.read_json(folder / "progress.json", "progress")
    iris.fields(progress, "progress", profile="Iris2022", compatibility=2, protocol=4, version=1)
    iris.require(isinstance(progress["runId"], str) and progress["runId"], "Missing runId")
    iris.fields(progress["checkpoints"][-1], "last checkpoint", stage=14, state="complete",
                history=92, checks=2100, primaryIterations=22)
    names = ("experiment.json", "traces.bin", "iris-traces.bin")
    hashes = {}
    for i in range(3):
        path = folder / f"roundtrip{i}"
        for name in names:
            digest = sha256()
            with (path / name).open("rb") as stream:
                for chunk in iter(lambda: stream.read(1 << 20), b""):
                    digest.update(chunk)
            value = digest.hexdigest()
            iris.require(hashes.setdefault(name, value) == value, f"roundtrip{i}: changed {name}")
    report = iris.read_json(folder / "roundtrip0/experiment.json", "report")
    iris.fields(report, "report", schema="pulse.experiment/1", id=progress["runId"], pattern="Iris2022",
                traceVersion=2, fullTraces=True, complete=True, irisTraces=2100, subject="NNeuronLearner")
    iris.fields(report["settings"], "settings", compatibility=2, step=1/HZ, delay=.1, pulseLength=.001,
                frequency=1.5, threshold=.0115, trainingThreshold=100, outputThreshold=.0115)
    iris.fields(report["study"], "study", protocol=4, name="Iris2022", target="51", additional="61",
                fromUnit=True, primaryIterations=22, stages=14, partial=[])
    for name in names[1:]:
        iris.require(hashes[name] == report["sha256"][name], f"report: wrong SHA-256 for {name}")
    stages = report["stages"]
    iris.require(len(report["history"]) == 92 and len(stages) == 14, "Incomplete experiment history")
    for row, expected in zip(stages, reference):
        label = f"stage {expected['stage']}"
        iris.structure(row, label)
        iris.fields(row, label, epoch=expected["stage"], D=expected["D"], S=expected["S"],
                    fp=expected["fp"], fn=expected["fn"], errors=expected["errors"],
                    **{"51": expected["response51"], "61": expected["response61"]})
        bits = row["bits"]
        iris.require(isinstance(bits, list) and all(type(x) is int for x in bits)
                     and bits == list(map(int, expected["bits"])), f"{label}: wrong response vector")
    return report, hashes, progress["checkpoints"][-1]


def verify(scenario: Path):
    """Check all three roundtrips without starting the solver or changing the scenario."""
    try:
        reference = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
        control = iris.read_json(iris.CONTROL, "control")
        report, hashes, final = check_reports(scenario, reference["stages"])
        # NNeuronLearner::EffectiveDelay rounds nonnegative delays to 0.1 ms.
        # The common 100 ms delay is added separately in SetInputPattern.
        lines = (iris.PROFILE / "input_data.txt").read_text(encoding="ascii").splitlines()
        edges = [[1000 + math.floor(float(x)*10000 + .5) for x in line.split()] for line in lines]
        folder = scenario / "roundtrip0"
        with (folder / "traces.bin").open("rb") as training, (folder / "iris-traces.bin").open("rb") as answers:
            result = check_streams(training, answers, edges, report["history"], report["stages"], control)
        for key, value in (("trainingSeconds", report["seconds"]), ("modelSeconds", report["study"]["modelSeconds"])):
            iris.require(abs(result[key]-value) <= 1e-8 and abs(result[key]-final[key]) <= 1e-8, f"Wrong {key}")
        return dict(version=1, profile="Iris2022", runId=report["id"], roundtrips=3, sha256=hashes, **result)
    except (OSError, KeyError, TypeError, IndexError, OverflowError) as exc:
        raise ValueError(f"Invalid Iris2022 trace file or field: {exc}") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--out", type=Path, help="New report file, defaults to stdout")
    args = parser.parse_args()
    try:
        text = json.dumps(verify(args.scenario), indent=2, allow_nan=False)
        if args.out:
            with args.out.open("x", encoding="utf-8") as file:
                print(text, file=file)
        else:
            print(text)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
