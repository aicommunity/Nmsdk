"""Synthetic controls for Fig5 measurements. No dispatcher or installed data required."""
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

import fig5_signals as signals


def matrix(first=1, second=1):
    rows = []
    for i in range(3200):
        x = first if 800 <= i <= 807 else second if 2400 <= i <= 2407 else 0
        rows.append([i / 8000, (i + 1) / 8000, -1, 0, -1, -2, 0, -1, x])
    return rows


def pack(rows):
    return b"".join(struct.pack("<9d", *r) for r in rows)


class Fig5Signals(unittest.TestCase):
    def test_exact_matrix_and_compressed_stream(self):
        raw = pack(matrix())
        payload = struct.pack(">I", 230400) + zlib.compress(raw)
        self.assertEqual(signals.decode_dat(payload), raw)
        for bad in (payload[:4], payload[:-1], payload + b"!", b"\0" * 4 + payload[4:],
                    payload[:4] + zlib.compress(raw + b"!"), payload[:4] + zlib.compress(raw[:-8])):
            with self.assertRaises(ValueError):
                signals.decode_dat(bad)
        for bad in (raw[:-72], raw + bytes(8), raw[:-8]):
            with self.assertRaises(ValueError):
                signals.analyse(bad)
        with self.assertRaises(ValueError):
            signals.compare_archive(raw[:-72], raw[:-72])

    def test_both_clocks_and_all_channels(self):
        for column in range(9):
            rows = matrix()
            rows[234][column] = math.nan if column % 2 else math.inf
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, "234"):
                signals.analyse(pack(rows))
        for col in (0, 1):
            for shift in (-.000125, 2e-12):
                rows = matrix()
                rows[917][col] += shift
                with self.subTest(col=col, shift=shift), self.assertRaisesRegex(ValueError, f"t{col} at tick 917"):
                    signals.analyse(pack(rows))

    def test_inclusive_windows_ties_and_end_of_tick(self):
        rows = matrix()
        for start, end in ((839, 1599), (2439, 3199)):
            rows[start - 1][2] = rows[start - 1][5] = 9
            rows[start][2] = rows[end][2] = .25
            rows[end][5] = .5
            rows[start][1] -= 2e-13
            rows[end][1] += 2e-13
        rows[1600][2] = rows[1600][5] = 10
        results = signals.analyse(pack(rows))["maxima"]
        for w, lo, hi in zip(results, (105, 305), (200, 400)):
            self.assertEqual(w["CSNM"], dict(tick=lo * 8 - 1, t1_ms=lo, potential=.25))
            self.assertEqual(w["IaF"], dict(tick=hi * 8 - 1, t1_ms=hi, potential=.5))
            self.assertEqual(w["delta_IaF_minus_CSNM_ms"], 95)

    def test_spikes_use_start_and_offset_in_seconds(self):
        rows = matrix()
        rows[817][3:5] = 1, .00005
        rows[2420][6:8] = 1, .000025
        result = signals.analyse(pack(rows))
        self.assertAlmostEqual(result["discharges"]["CSNM"][0]["time_ms"], 102.175)
        self.assertAlmostEqual(result["discharges"]["IaF"][0]["time_ms"], 302.525)
        self.assertAlmostEqual(result["discharges"]["IaF"][0]["offset_ms"], .025)
        self.assertEqual(result["pulses"][0]["discharges_ms"]["IaF"], [])
        self.assertEqual(result["pulses"][1]["discharges_ms"]["CSNM"], [])
        # A peak at 105 ms can occur even with no discharge in this interval.
        self.assertEqual(result["maxima"][0]["IaF"]["t1_ms"], 105)

    def test_correct_differences_cannot_hide_a_common_time_shift(self):
        rows = matrix()
        for i in (913, 2513):
            rows[i][2] = rows[i + 11][5] = 0
        for i, marker, offset in ((817, 3, 5.559371272101999e-05), (820, 6, 2.2470068419352178e-05),
                                  (2417, 3, 5.542578274616971e-05), (2420, 6, 2.225950895808637e-05)):
            rows[i][marker:marker+2] = 1, offset
        for index in (0, 1):
            result = signals.analyse(pack(rows))
            signals.check_reference(result)
            w = result["maxima"][index]
            for name in ("CSNM", "IaF"):
                w[name]["t1_ms"] -= .125  # substituting t0 for t1
            self.assertEqual(w["IaF"]["t1_ms"] - w["CSNM"]["t1_ms"], 1.375)
            with self.assertRaisesRegex(ValueError, "recovery marks"):
                signals.check_reference(result)
            result = signals.analyse(pack(rows))
            for name in ("CSNM", "IaF"):
                result["discharges"][name][index]["time_ms"] += .125  # substituting t1 for t0
            with self.assertRaisesRegex(ValueError, "discharge times"):
                signals.check_reference(result)

    def test_exact_tick_boundaries_and_pre_input_event(self):
        rows = matrix()
        for tick, shift in ((1, 0), (799, .000125), (2400, 0), (3199, .000125)):
            rows[tick][3:5] = 1, shift
        spikes = signals.analyse(pack(rows))["discharges"]["CSNM"]
        self.assertEqual([s["segment"] for s in spikes], [0, 1, 2, 2])
        for spike, expected in zip(spikes, (.125, 100, 300, 400)):
            self.assertAlmostEqual(spike["time_ms"], expected)

    def test_invalid_marker_or_offset_is_never_an_absent_spike(self):
        for col in (3, 6):
            for flag, offset in ((0, -.5), (0, 0), (0, .00005), (1, -1), (1, -1e-18),
                                 (1, math.nextafter(.000125, 1)), (2, 0), (.5, 0), (-1, -1)):
                rows = matrix()
                rows[801][col:col+2] = flag, offset
                with self.subTest(col=col, flag=flag, offset=offset), self.assertRaisesRegex(ValueError, "marker/offset"):
                    signals.analyse(pack(rows))

    def test_zero_input_and_absence_of_events_are_meaningful(self):
        report = signals.analyse(pack(matrix(.25, 0)), (.25, 0))
        self.assertEqual(report["discharges"], {"CSNM": [], "IaF": []})
        self.assertEqual([(p["height"], p["duration_ms"]) for p in report["pulses"]], [(.25, 1), (0, 0)])
        self.assertEqual(len(report["maxima"]), 2)

    def test_displaced_truncated_or_variable_pulses(self):
        for tick, value in ((799, .75), (800, 0), (801, .5), (807, 0), (808, .75), (2399, .5),
                            (2400, 0), (2401, 1), (2407, 0), (2408, .5), (3199, 1e-14)):
            rows = matrix(.75, .5)
            rows[tick][8] = value
            with self.subTest(tick=tick), self.assertRaisesRegex(ValueError, f"tick {tick}:"):
                signals.analyse(pack(rows), (.75, .5))
        with self.assertRaises(ValueError):
            signals.analyse(pack(matrix(1, .5)), signals.HEIGHTS["E"])

    def test_difference_away_from_a_peak(self):
        rows = matrix()
        before = pack(rows)
        rows[123][5] += 2e-12
        after = pack(rows)
        self.assertEqual(signals.analyse(before)["maxima"], signals.analyse(after)["maxima"])
        diff = signals.compare_archive(before, after)
        self.assertEqual((diff["tick"], diff["column"]), (123, "IaF.Output[0]"))

    def test_pilot_peaks_and_spikes_are_independent(self):
        rows = matrix(.25, .5)
        rows[858][2] = rows[858][5] = rows[2457][2] = rows[2458][5] = 0
        signals.check_pilot_response("C", signals.analyse(pack(rows)))
        # A formally valid marker and offset no longer describe the silent C trial.
        rows[825][3:5] = 1, .000025
        with self.assertRaisesRegex(ValueError, "CSNM discharge ticks"):
            signals.check_pilot_response("C", signals.analyse(pack(rows)))
        rows[825][3:5] = 0, -1
        rows[2459][5] = .25
        with self.assertRaisesRegex(ValueError, "IaF maximum ticks"):
            signals.check_pilot_response("C", signals.analyse(pack(rows)))

    def test_pilot_rejects_an_unchanged_neuron_under_a_changed_input(self):
        for left, right, tick in (("A", "C", 800), ("D", "E", 2400)):
            a, b = matrix(*signals.HEIGHTS[left]), matrix(*signals.HEIGHTS[right])
            # The input alone has the expected first difference, even with
            # identical neuron outputs in a primary and its exact replay.
            def compare():
                signals.check_contrast({left: pack(a), right: pack(b)}, left, right, tick)

            for col, model in ((2, "CSNM"), (5, "IaF")):
                with self.subTest(case=left, model=model), self.assertRaisesRegex(ValueError, model):
                    compare()
                a[tick][col] += a[tick][8] - b[tick][8]
            compare()
            b[tick - 1][2] += .1
            with self.assertRaisesRegex(ValueError, "histories"):
                compare()

    def test_named_laboratory_projection_and_engine(self):
        rows = matrix()
        projection = pack(rows)
        columns = [f"extra{i}" for i in range(21)] + signals.COLUMNS[::-1]
        full = b"".join(struct.pack("<30d", *([0] * 21), *reversed(row)) for row in rows)
        engine = "a" * 64
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp)
            (lab / "completed").mkdir()
            (lab / "fixed").mkdir()
            fixed = lab / "fixed/trace.bin"
            fixed.write_bytes(projection)
            files = {}

            def record(name, value):
                payload = value if isinstance(value, bytes) else json.dumps(value).encode()
                (lab / "completed" / name).write_bytes(payload)
                files[name] = sha256(payload).hexdigest()

            record("trace.bin", full)
            record("trace.json", dict(columns=columns, hz=8000))
            record("experiment.json", dict(hz=8000, duration=400, name="Fig5", state="Complete",
                                           changes={}, runId="run", referenceId="ref"))
            digest = sha256(projection).hexdigest()
            observation = dict(observations=dict(record=dict(trace="run", sha256=files["trace.bin"])))
            report = dict(version=1, status="passed", columns=signals.COLUMNS, fullColumns=columns, files=files,
                          original=observation, reopened=observation, fixed=dict(traceSha256=digest),
                          sha256=dict(console=engine, projection=digest),
                          completed=dict(width=30, ticks=3200, sha256=files["trace.bin"],
                                         experiment_sha256=files["experiment.json"], selected_sha256=digest))
            metadata = lab / "fig5-lab.json"
            metadata.write_text(json.dumps(report), encoding="utf-8")
            self.assertEqual(signals.laboratory_projection(fixed, engine), projection)
            with self.assertRaisesRegex(ValueError, "engines"):
                signals.laboratory_projection(fixed, "b" * 64)
            # Even consistent hashes for a different laboratory recording
            # cannot prove that the nine supplied columns came from it.
            extra = bytearray(full)
            struct.pack_into("<d", extra, 27 * 8, .25)
            record("trace.bin", bytes(extra))
            observation["observations"]["record"]["sha256"] = report["completed"]["sha256"] = files["trace.bin"]
            metadata.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "measured laboratory projection"):
                signals.laboratory_projection(fixed, engine)
            columns[0] = "CSNM.Output[0]"
            record("trace.json", dict(columns=columns, hz=8000))
            metadata.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                signals.laboratory_projection(fixed, engine)

    def test_identical_levels_cannot_validate_an_omitted_assignment(self):
        changes = []
        for tick, order, before, value in ((800, 0, 1, .25), (800, 1, .25, .75), (801, 0, .75, .5), (802, 0, .5, .5)):
            changes.append(dict(completedTicks=str(tick), order=str(order), actor="browser", previous=before,
                                accepted=value, modelTimeSeconds=tick / 8000,
                                target=dict(object="PGenerator", parameter="Amplitude", unit="1")))
        signals.check_events("A", changes, False)
        signals.check_events("B", changes[:-1], False)
        with self.assertRaises(ValueError):
            signals.check_events("A", changes[:-1], False)
        with self.assertRaises(ValueError):
            signals.check_events("A", changes, True)
        with self.assertRaises(ValueError):
            signals.check_events("A", [changes[1], changes[0], *changes[2:]], False)


if __name__ == "__main__":
    unittest.main()
