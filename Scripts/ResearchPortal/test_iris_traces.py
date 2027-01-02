"""Short synthetic QDataStream fixtures for iris_traces. No solver or external runs."""
from io import BytesIO
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

if __package__:
    from . import iris_traces as trace
else:
    import iris_traces as trace


def size(n):
    return struct.pack(">I", n)


def vector(values):
    return size(len(values)) + b"".join(struct.pack(">d", x) for x in values)


def window(*, extra=0, amplitude=1.0, modify=None):
    frames = []
    for k in range(6 + extra):
        j = k - extra
        data = dict(time=k/2000, soma_sum=10 if j == 4 else 0, output=amplitude if j == 3 else 0,
                    sources=[int(i <= j < i+2) for i in range(5)], dendrites=[0]*5,
                    somas=[2 if j == 4 else 0]*5)
        if modify:
            modify(k, data)
        frames.append(struct.pack(">ddd", data["time"], data["soma_sum"], data["output"])
                      + vector(data["sources"]) + vector(data["dendrites"]) + vector(data["somas"])
                      + vector([])*4)
    return size(len(frames)) + b"".join(frames)


def pack(raw, tail=b""):
    data = size(len(raw)) + zlib.compress(raw) + tail
    return size(len(data)) + data


class IrisTraces(unittest.TestCase):
    edges = [0, 5, 10, 15, 20]

    def test_first_response_and_following_response(self):
        stream = BytesIO(pack(window(extra=1)) + pack(window(amplitude=0)))
        first = trace.block(stream, 7, "first", packed=True)
        other = trace.block(stream, 6, "second", packed=True)
        self.assertEqual(trace.signal(first, "first", self.edges, transition=1), 1)
        self.assertEqual(trace.signal(other, "second", self.edges), 0)
        self.assertFalse(stream.read())
        with self.assertRaisesRegex(ValueError, "uncompressed length"):
            trace.block(BytesIO(pack(window())), 7, "first", packed=True)
        with self.assertRaisesRegex(ValueError, "input 1"):
            trace.signal(other, "missing transition", self.edges, transition=1)

    def test_strict_readout_at_any_tick(self):
        for value, expected in ((0, 0), (.001, 0), (.0010001, 1), (1, 1)):
            self.assertEqual(trace.signal(window(amplitude=value)[4:], "readout", self.edges), expected)

    def test_transition_tick_cannot_set_the_first_decision(self):
        for pulse, expected in ((0, 0), (1, 1), (6, 1)):
            data = window(extra=1, amplitude=0, modify=lambda k, row: row.update(output=int(k == pulse)))
            with self.subTest(pulse=pulse):
                self.assertEqual(trace.signal(data[4:], "first", self.edges, transition=1), expected)

    def test_same_wrong_settings_in_all_three_reports(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        folder = Path(private.name)
        final = dict(stage=14, state="complete", checks=2100, history=92, primaryIterations=22)
        progress = dict(profile="Iris2022", compatibility=2, protocol=4, version=1, runId="sample", checkpoints=[final])
        (folder/"progress.json").write_text(json.dumps(progress), encoding="utf-8")
        settings = dict(compatibility=2, step=.0005, delay=.1, pulseLength=.001, frequency=1.5,
                        threshold=.0115, trainingThreshold=100, outputThreshold=.0115)
        reports = [folder / f"roundtrip{i}" for i in range(3)]
        for path in reports:
            path.mkdir()
            (path/"traces.bin").write_bytes(window())
            (path/"iris-traces.bin").write_bytes(pack(window(extra=1)))
        # Stop at the header checks. An identical but incorrect setting is
        # already a failure, even if all three files agree byte for byte.
        for key in ("frequency", "threshold", "trainingThreshold", "outputThreshold"):
            document = dict(schema="pulse.experiment/1", id="sample", pattern="Iris2022", traceVersion=2,
                            fullTraces=True, complete=True, irisTraces=2100, subject="NNeuronLearner",
                            settings={**settings, key: settings[key]*2})
            for path in reports:
                (path/"experiment.json").write_text(json.dumps(document), encoding="utf-8")
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "settings: expected "+key):
                trace.check_reports(folder, [])

    def test_training_soma_peaks_and_times(self):
        data = trace.block(BytesIO(window()), 6, "train", packed=False)
        saved = dict(peaks=[2]*5, times=[.002]*5)
        trace.signal(data, "train", self.edges, training=saved)
        for key in saved:
            with self.assertRaisesRegex(ValueError, f"soma {key}"):
                trace.signal(data, "train", self.edges, training={**saved, key: [0]*5})

    @patch.object(trace, "WINDOW", 6)
    def test_interleaving_checks_clock_bits_and_exhaustion(self):
        # Two short responses between two batches. The next training timestamp
        # must include 7+6 test ticks but the training-only clock must not.
        history, control = [], {"training": []}
        for i in range(1, 33):
            seconds = (6*i + (13 if i > 27 else 0))/2000
            graph = dict(lengths=[1]*5, synapses=[1]*5)
            history.append(dict(graph=graph, seconds=seconds, peaks=[2]*5, times=[.002]*5))
            control["training"].append(dict(D=[1]*5, S=[1]*5, time=seconds))
        outputs = (pack(window(extra=1)) + pack(window(amplitude=0)))*2
        stages = [{"bits": [1, 0]}, {"bits": [1, 0]}]

        def verify(data):
            trace.check_streams(BytesIO(window()*32), BytesIO(data), [self.edges]*61,
                                history, stages, control)

        with self.assertRaisesRegex(ValueError, "Incomplete Iris2022 clock"):
            verify(outputs)
        with self.assertRaisesRegex(ValueError, "Trailing data"):
            verify(outputs+b"x")
        with self.assertRaisesRegex(ValueError, "row 2: truncated"):
            verify(outputs[:-1])
        stages[1]["bits"][0] = 0
        with self.assertRaisesRegex(ValueError, "stage 2 row 1: expected 0, signal gives 1"):
            verify(outputs)
        history[27]["seconds"] -= .0005
        with self.assertRaisesRegex(ValueError, "training 28: wrong absolute time"):
            verify(outputs)

    def test_wrong_qt_framing_or_compression(self):
        raw = window()
        cases = (b"", pack(raw)[:-1], pack(raw, b"junk"), pack(raw, zlib.compress(raw)),
                 pack(size(5)+raw[4:]), size(0xffffffff), size(10)+size(len(raw))+b"broken")
        for i, data in enumerate(cases):
            with self.subTest(case=i), self.assertRaisesRegex(ValueError, "case"):
                trace.block(BytesIO(data), 6, "case", packed=True)
        for data in (raw[:-1], size(5) + raw[4:]):
            with self.assertRaisesRegex(ValueError, "train"):
                trace.block(BytesIO(data), 6, "train", packed=False)

    def test_wrong_channel_even_with_an_unchanged_decision(self):
        with self.assertRaisesRegex(ValueError, "timing or width"):
            trace.signal(window()[4:], "reordered inputs", [10, 5, 0, 15, 20])
        for change, message in (
                (dict(time=.0007), "local time"),
                (dict(output=math.nan), "nonfinite"),
                (dict(dendrites=[0, 0, math.inf, 0, 0]), "nonfinite"),
                (dict(soma_sum=.25), "soma sum"),
                (dict(sources=[1, 0, 0, 0, 0]), "timing or width"),
                (dict(sources=[.5, 1, 0, 0, 0]), "wrong input pulse"),
                (dict(sources=[0]*4, dendrites=[0]*6), "vector lengths")):
            data = window(modify=lambda k, row: row.update(change) if k == 1 else None)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                trace.signal(data[4:], "row 61", self.edges)


if __name__ == "__main__":
    unittest.main()
