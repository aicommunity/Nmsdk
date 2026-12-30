"""Reconstruct Fig5 control and replay records independently of the queue and HTTP clients."""
from copy import deepcopy
import re
import unittest

from fig5_signals import check_pilot_response, analyse, read_archive
from test_worker_schedule_lesson import DOC, COLUMNS, digest, read, require
from test_worker_replay_lesson import manifest, receipt

TARGET = {"object": "PGenerator", "parameter": "Amplitude", "unit": "1"}
SCHEDULES = {"A": [(801, .5), (800, .25), (802, .5), (800, .75)],
             "B": [(801, .5), (800, .25), (800, .75)],
             "C": [(801, .5), (800, .25), (802, .5)], "D": [(2400, .5)], "E": [(2401, .5)]}
FIXED = "11c241ac9a77db662b52a97567887f9e600edad032de2a85b508b11292f5f17e"
STIMULATED = "04c0bfcf0896812bb9bdff202a3e3924a16002f82a951c036e586b4f14bd714f"
ARCHIVE = DOC.parents[1] / "Bin/Configs/NeuronLab/References/Fig5.dat"
BINARIES = ("NeuronLabProbe", "NeuroModeler", "NeuroModelerConsole", "NeuroModelerDispatcher", "NeuroModelerPortal")


def is_hash(value):
    return bool(re.fullmatch("[0-9a-f]{64}", value))


def reconstruct(platform, case, rows, trace, seen):
    """Use submission order for the primary schedule, model order for replay."""
    primary = rows["primary"]["run"]["runId"]
    inputs = []
    for i, cmd in enumerate(rows["submitted"], 1):
        require(cmd["action"] == "stimulate" and cmd["id"] == primary and cmd["command"] not in seen,
                "Unrelated or repeated browser command")
        seen.add(cmd["command"])
        inputs.append(dict(actor="browser", channelId="1", commandId=str(i), runId=primary,
                           target=TARGET, tick=str(cmd["tick"]), value=cmd["amplitude"]))
    require([(int(e["tick"]), e["value"]) for e in inputs] == SCHEDULES[case], "Wrong submitted sequence")
    ordered = sorted(inputs, key=lambda e: int(e["tick"]))
    require([int(e["commandId"]) for e in ordered] == rows["executionOrder"], "Lost same-tick order")
    channel = dict(channelId="1", controls=[TARGET], frequencyHz=8000, targetTicks="3200")
    previous = None
    for role in ("primary", "replay"):
        item = rows[role]
        run = item["run"]
        key, instance = run["runId"], run["instanceId"]
        require(key != instance and key not in seen and instance not in seen, "Run or instance ID reused")
        seen.update((key, instance))
        expected = dict(execution="background", initiatedBy="browser", instanceId=instance,
                        machineId=platform["machine"], mode="interactive", ownerId=platform["owner"],
                        projectId="5", revision="1", runId=key)
        approval = None
        schedule = inputs
        if role == "replay":
            expected["replayOf"] = primary
            approval = dict(version=2, initiatedBy="browser", instanceId=instance, runId=key, replayOf=primary,
                            requestSha256=digest(previous), receiptSha256=rows["primary"]["receipt"], schedule=inputs)
            require(digest(approval) == item["approval"], "Replay not bound to the approved primary")
            schedule = [dict(e, actor="replay", runId=key) for e in ordered]
        require(run == expected and digest(schedule) == item["schedule"], "Wrong job or schedule")
        job = dict(changeCount="0", changes=[], channels=[channel], format="NeuroModeler.Experiment/1",
                   initial=platform["initial"], run=expected)
        changes = []
        last, amplitude = None, 1
        for e in sorted(schedule, key=lambda v: int(v["tick"])):
            tick = int(e["tick"])
            order = 0 if tick != last else order + 1
            changes.append(dict(accepted=e["value"], actor=e["actor"], channelId="1", commandId=e["commandId"],
                                completedTicks=str(tick), modelTimeSeconds=tick / 8000, order=str(order),
                                previous=amplitude, runId=key, target=TARGET))
            last, amplitude = tick, e["value"]
        journal = dict(job, changes=changes, changeCount=str(len(changes)))
        require(item["trace"] == trace and item["matchesArchive"] is (case == "E"), "Publication comparison")
        require(digest(journal) == item["journal"] and is_hash(item["httpSha256"]), "Wrong journal")
        artifact = manifest(job, journal, trace, schedule, approval)
        require(digest(artifact) == item["manifest"] and digest(receipt(journal, artifact)) == item["receipt"],
                "Manifest or receipt mismatch")
        if approval:
            binding = dict(approvalSha256=digest(approval), receiptSha256=item["receipt"], runId=key, version=1)
            require(item["binding"] == digest(binding), "Replay not bound to its own receipt")
        elif case == "A":
            missing = dict(version=1, initiatedBy="browser", instanceId="3", runId="1", replayOf=primary,
                           requestSha256=digest(job), receiptSha256=item["receipt"], schedule=inputs[:2]+inputs[3:])
            require(platform["missing802"] == dict(omitted=inputs[2], approvalSha256=digest(missing), exitCode=64,
                    diagnostic="PGenerator.Amplitude at tick 802, commandId=3: approval and archive differ"),
                    "Unverified missing-event refusal")
        previous = job


def laboratory(base, platform):
    lab = platform["laboratory"]
    require(lab["status"] == "passed" and lab["completed"]["ticks"] == 3200 and
            lab["completed"]["width"] == len(set(lab["fullColumns"])) == len(lab["fullColumns"]) == 30 and
            lab["completed"]["sha256"] == lab["files"]["trace.bin"] and
            lab["completed"]["selected_sha256"] == lab["sha256"]["projection"] == FIXED and
            len(lab["files"]) == 16 and len(lab["panels"]) == 6, "Invalid full recording")
    require(all(lab["sha256"][k] == platform["binaries"][n]
                for k, n in zip(("driver", "gui", "console"), BINARIES)), "Wrong executables")
    before = lab["original"]["observations"]
    after = lab["reopened"]["observations"]
    require(after == {k: before[k] for k in ("record", "full")} and lab["reopened"]["lab"]["run"] is None
            and lab["original"]["lab"]["run"]["ticks"] == 3200, "Restoration performed a new calculation")
    require(before["archive"]["trace"] != before["record"]["trace"] == before["full"]["trace"],
            "Reference confused with run")
    for mode in ("archive", "record", "full"):
        chart = before[mode]
        names = COLUMNS if mode == "archive" else lab["fullColumns"]
        checksum = base["archive"]["traceSha256"] if mode == "archive" else lab["files"]["trace.bin"]
        require(chart["sha256"] == checksum and chart["columns"] == len(names) and
                (chart["startMs"], chart["endMs"]) == ((0, 400) if mode == "full" else (105, 200)),
                "Wrong laboratory selection")
        for model, t in zip(("CSNM", "IaF"), (302.125, 302.5)):
            reading = chart["readings"][model]
            peak = base["archive"]["maxima"][0][model]
            require(reading["clock"] == "t1" and reading["signal"] == model+".Output[0]" and
                    reading["column"] == names.index(reading["signal"]) and reading["unit"] == "a.u." and
                    float(reading["tMaxMs"]) == (t if mode == "full" else peak["t1_ms"]), "Wrong clock or peak")
            if mode != "full":
                require(abs(float(reading["max"]) - peak["potential"]) < 1e-11, "Wrong table reading")
            require(lab["panels"]["completed-"+model+".png"] == lab["panels"]["reopened-"+model+".png"],
                    "Changed panel after reopening")

def measured(base):
    expected = analyse(read_archive(ARCHIVE), (1, 1))
    require(expected == base["archive"] and base["columns"] == COLUMNS and
            base["fixed"] == dict(expected, traceSha256=FIXED), "Fixed measurements changed")
    require(base["maxAbsoluteError"] == [0, 2**-54, 0, 0, 0, 0, 0, 0, 0], "Unexpected numerical difference")
    observations = base["observations"]
    require(set(observations) == set(SCHEDULES) and observations["A"] == observations["B"] and
            observations["A"]["traceSha256"] == STIMULATED and
            observations["E"] == dict(base["fixed"], firstArchiveDifference=None), "Control equality")
    for case, response in observations.items():
        check_pilot_response(case, response)
        first = response["firstArchiveDifference"]
        if case != "E":
            require(first["tick"] == (2400 if case == "D" else 800) and first["column"] == COLUMNS[2] and
                    first["archive"] != first["observed"], "Wrong first archive difference")
        heights = {"A": [.75, .5], "B": [.75, .5], "C": [.25, .5], "D": [1, .5], "E": [1, 1]}
        for i, t in enumerate((100, 300)):
            p = response["pulses"][i]
            require(p["height"] == heights[case][i] and p["duration_ms"] == 1 and p["start_ms"] == t and
                    p["end_ms"] == t+1 and p["tick"] == t*8, "Unexpected stimulus")
            w = response["maxima"][i]
            require(w["window_ms"] == [t+5, t+100] and w["delta_IaF_minus_CSNM_ms"] ==
                    w["IaF"]["t1_ms"] - w["CSNM"]["t1_ms"], "Changed measurement window")
            for model in ("CSNM", "IaF"):
                peak = w[model]
                require(peak["t1_ms"] == (peak["tick"]+1)/8, "Potential sampled at wrong end")
                times = []
                for discharge in response["discharges"][model]:
                    if discharge["segment"] == i+1:
                        require(0 <= discharge["offset_ms"] <= .125 and
                                abs(discharge["time_ms"] - discharge["tick"]/8 - discharge["offset_ms"]) < 1e-10,
                                "Wrong event offset")
                        times.append(discharge["time_ms"])
                require(p["discharges_ms"][model] == times, "Wrong discharge count or time")
    for pair, event, order, first, csnm, iaf in (("A/B", 802, 0, None, None, None),
                                                ("A/C", 800, 1, 800, 825, 830),
                                                ("D/E", 2400, 0, 2400, 2417, 2420)):
        result = base["comparisons"][pair]
        diff = result["firstEvent"]
        require(diff["tick"] == event and diff["order"] == order and diff["right"] is None and
                diff["left"]["completedTicks"] == str(event), "First event difference")
        require(result["firstTick"] == first and result["identicalBytes"] is (first is None), "Trace comparison")
        for column, tick in zip(COLUMNS, (None, None, first, csnm, csnm, first, iaf, iaf, first)):
            delta = result["firstBySignal"][column]
            require((delta is None) if tick is None else
                    (delta["tick"] == tick and delta["left"] != delta["right"]), "Wrong per-signal difference")
    repeated = base["comparisons"]["A/B"]["firstEvent"]["left"]
    require(repeated["previous"] == repeated["accepted"] == .5, "Omission must be numerically invisible")


def browser_signals(name, client, base):
    require(client["browser"] == name and client["status"] == "passed" and
            client["skills"] == ["Pulse", "Event", "Peak", "Claim"] and
            client["requests"] == ["/", "/archive/Fig5.json", "/plot.js", "/portal.css", "/portal.js"],
            "Lesson unexpectedly uses a worker or omits a skill")
    frames = [("events", 320), ("events", 390), ("events", 1360), ("peaks", 320), ("claim", 1360)]
    require(client["viewports"] == [dict(stage=s, width=w) for s, w in frames] and
            set(client["screenshots"]) == {f"{name}-{s}-{w}.png" for s, w in frames}
            and all(is_hash(v) for v in client["screenshots"].values()), "Missing browser layout")
    archive = base["archive"]
    require(len(client["pulses"]) == 2, "Second pulse is required")
    for i, pulse in enumerate(client["pulses"]):
        start = 800+1600*i
        require((pulse["start"], pulse["end"], pulse["durationMs"]) == (start, start+7, 1), "Pulse duration")
        for model in ("CSNM", "IaF"):
            event = archive["discharges"][model][i]
            peak = archive["maxima"][i][model]
            item = pulse["models"][model]
            tick = event["tick"]
            require(item["tick"] == tick and abs(item["t0Ms"] - tick/8) < 1e-10 and
                    abs(item["t1Ms"] - (tick+1)/8) < 1e-10 and item["offsetMs"] == event["offset_ms"] and
                    item["eventMs"] == event["time_ms"] and item["peakTick"] == peak["tick"] and
                    item["peakMs"] == peak["t1_ms"], "Wrong browser measurements")


def verify(report):
    base = report["base"]
    measured(base)
    prior = read("QueueReplay")["platforms"]
    require(set(report["platforms"]) == set(prior) and len(prior) == 5, "Missing operating system or machine")
    seen = set()
    for site, platform in list(report["platforms"].items())+[("web", report["beforeBrowserReview"])]:
        previous = prior["local" if site == "web" else site]
        require(platform["qt"] == previous["qt"] and set(platform["binaries"]) == set(BINARIES) and
                all(is_hash(h) for h in platform["binaries"].values()), "Missing binary record")
        if site not in ("local", "web"):
            require(all(platform["binaries"][k] == previous["binaries"][k] for k in BINARIES[1:]),
                    "Unexpected remote application change")
        require(platform["initial"] == dict(engineSha256=platform["binaries"]["NeuroModelerConsole"],
                experiment="neuron:variant:Fig5", publication="neuron:publication:2022",
                snapshotSha256=digest(platform["snapshot"])), "Unverified snapshot or engine")
        laboratory(base, platform)
        require(set(platform["cases"]) == set(SCHEDULES), "Missing control")
        for name, case in platform["cases"].items():
            reconstruct(platform, name, case, base["observations"][name]["traceSha256"], seen)
    for name in ("chromium", "firefox"):
        browser_signals(name, report["browsers"][name], base)

def practice(report):
    ids, receipts = set(), set()
    for name in ("chromium", "firefox"):
        client = report["practice"][name]
        require(client["status"] == "passed" and client["browser"] == name and
                set(client["cases"]) == {"D", "E"}, "Browser practice incomplete")
        for key in ("D", "E"):
            require(is_hash(client["screenshots"][key+"-compact.png"]), "Missing compact replay view")
            case = client["cases"][key]
            obs = report["base"]["observations"][key]
            markers = sorted((dict(model=model, tick=event["tick"], timeMs=event["time_ms"])
                              for model in ("CSNM", "IaF") for event in obs["discharges"][model]),
                             key=lambda e: e["timeMs"])
            for role in ("primary", "replay"):
                item = case[role]
                height = .5 if key == "D" else 1
                require(item["changeTick"] == SCHEDULES[key][0][0] and item["actor"] ==
                        ("browser" if role == "primary" else "replay"), "Wrong practice command")
                require(item["signals"] == {str(t): height if 2400 <= t < 2408 else 0 for t in range(2399, 2409)}
                        and item["events"] == markers, "Incorrect event or recorded pulse")
                require(item["matchesArchive"] is (key == "E") and item["traceSha256"] == obs["traceSha256"] and
                        is_hash(item["receiptSha256"]) and is_hash(client["screenshots"][key+"-"+role+".png"]),
                        "Wrong browser result")
                ids.add(item["id"])
                receipts.add(item["receiptSha256"])
            require(case["replay"]["comparison"] == "match" and
                    case["replay"]["replayOf"] == case["primary"]["id"], "Wrong practice replay")
    require(len(ids) == len(receipts) == 8, "Missing independent practice launches")


class Fig5PilotLesson(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read("Fig5Pilot")

    def test_pilot(self):
        verify(self.data)
        practice(self.data)

    def test_hidden_assignment_cannot_be_removed(self):
        altered = deepcopy(self.data)
        del altered["platforms"]["local"]["cases"]["A"]["submitted"][2]
        with self.assertRaisesRegex(ValueError, "submitted"):
            verify(altered)

    def test_same_tick_order_matters(self):
        altered = deepcopy(self.data)
        altered["platforms"]["10.245.1.11"]["cases"]["A"]["executionOrder"] = [4, 2, 1, 3]
        with self.assertRaisesRegex(ValueError, "order"):
            verify(altered)

    def test_approval_is_specific_to_the_primary(self):
        altered = deepcopy(self.data)
        cases = altered["platforms"]["10.245.1.8"]["cases"]
        cases["A"]["replay"]["approval"] = cases["B"]["replay"]["approval"]
        with self.assertRaisesRegex(ValueError, "approved primary"):
            verify(altered)

    def test_unrelated_archive_not_credited(self):
        altered = deepcopy(self.data)
        altered["platforms"]["10.245.1.12"]["laboratory"]["reopened"]["observations"]["record"]["trace"] = "other"
        with self.assertRaisesRegex(ValueError, "Restoration"):
            verify(altered)

    def test_shift_both_maxima_without_changing_difference(self):
        altered = deepcopy(self.data)
        for event in altered["browsers"]["firefox"]["pulses"][1]["models"].values():
            event["peakMs"] -= .125
        with self.assertRaisesRegex(ValueError, "measurements"):
            verify(altered)

    def test_falling_into_a_neighbouring_tick_is_an_error(self):
        altered = deepcopy(self.data)
        altered["browsers"]["chromium"]["pulses"][0]["models"]["CSNM"]["tick"] = 816
        with self.assertRaisesRegex(ValueError, "measurements"):
            verify(altered)

    def test_same_numbers_as_archive_do_not_imply_empty_journal(self):
        altered = deepcopy(self.data)
        altered["platforms"]["10.245.1.15"]["cases"]["E"]["primary"]["journal"] = digest([])
        with self.assertRaisesRegex(ValueError, "journal"):
            verify(altered)

    def test_stimulus_without_second_discharge(self):
        altered = deepcopy(self.data)
        cases = altered["practice"]["firefox"]["cases"]
        cases["D"]["replay"]["events"] = cases["E"]["replay"]["events"]
        with self.assertRaisesRegex(ValueError, "Incorrect event"):
            practice(altered)

    def test_replay_can_match_the_original_and_differ_from_the_archive(self):
        altered = deepcopy(self.data)
        altered["practice"]["chromium"]["cases"]["D"]["replay"]["matchesArchive"] = True
        with self.assertRaisesRegex(ValueError, "Wrong browser result"):
            practice(altered)


if __name__ == "__main__":
    unittest.main()
