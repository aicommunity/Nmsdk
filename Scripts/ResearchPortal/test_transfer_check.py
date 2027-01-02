"""Synthetic fixtures exist only in memory. None represents a participant."""
from copy import deepcopy
from io import BytesIO
import unittest

from transfer_check import DOC, PENDING, check_record, expected, load
from transfer_reference import equivalent, measure


def fixture(sheet="F"):
    setup = dict.fromkeys("Nmsdk Rdk PulseLib Bin build os browser language".split(), "synthetic")
    setup.update(isolated=True, screens=[dict(width=1280, height=800, scalePercent=100)])
    record = dict(PENDING, code="P00", status="recorded", consent=True, experience="new", baseline="observed",
                  unseen=True, sheet=sheet, setup=setup, prediction="test", refutation="test",
                  elapsedSeconds=8, firstActionSeconds=0, observations=[
                      dict(second=0, kind="browser", note="fixture"), dict(second=8, kind="window", note="fixture")],
                  measurements=[], quote="test", review=dict(actions="independent", explanation="supported",
                                                             transfer="undetermined", reason="fixture"))
    for i, role in enumerate(("fixed", sheet + "a", sheet + "b", sheet + "b-repeat"), 1):
        repeat = i == 4
        plan = expected()[role.split("-")[0]]
        h = plan["heights"][sheet == "G"]
        record["measurements"].append(dict(
            role=role, id=str(i), receipt=str(i)*64, origin="window" if repeat else "browser",
            commands=plan["commands"], timesMs=[t / 8 for t, _ in plan["commands"]],
            signal=[0, h, h, h, 0], otherTick=2400 if sheet == "F" else 800, otherHeight=1,
            CSNM=plan["CSNM"], IaF=plan["IaF"], matchesArchive=plan["matchesArchive"],
            replayOf="3" if repeat else None, originalReceipt="3"*64 if repeat else None,
            comparison="match" if repeat else None))
    return record


def fake_trace():
    trace = []
    for t in range(3200):
        c, i = int(t == 2417), int(t == 2420)
        level = .25 if 800 <= t < 808 else 1 if 2400 <= t < 2408 else 0
        trace.append([t / 8000, (t + 1) / 8000, -.1, c, .00001 if c else -1, -.1, i, 0 if i else -1, level])
    return trace


class TestRehearsal(unittest.TestCase):
    def test_linux_designer_and_queue_against_windows_kits(self):
        trial = load(DOC.parent / "LinuxFig5Modes.json")
        kits = load(DOC.parent / "ParticipantKits.json")["kits"]
        build = load(DOC.parent / "UbuntuPortal.json")["build"]
        self.assertIs(trial["human"], False)
        self.assertEqual(trial["version"], build["version"])
        self.assertEqual(trial["programs"]["NeuroModelerPortal"], build["exeSha256"])
        self.assertEqual(trial["programs"]["NeuroModeler"], load(DOC.parent / "LinuxDesignerQueue.json")["gui"])
        plans = expected()
        self.assertEqual(set(trial["runs"]), set(plans))
        ids, receipts = set(), set()
        for case, plan in plans.items():
            entry = trial["runs"][case]
            self.assertEqual(entry["commands"], plan["commands"])
            self.assertEqual(entry["measurements"], {k: plan[k] for k in ("CSNM", "IaF", "heights")})
            for name in ("designer", "queue"):
                row = entry[name]
                ids.add(row["id"])
                receipts.add(row["receipt"])
                self.assertEqual(row["ticks"], 3200)
                for sheet in ("FG" if case == "fixed" else case[0]):
                    self.assertEqual(row["trace"], kits[sheet]["nativeTrial"]["runs"][case]["trace"])
        self.assertEqual((len(ids), len(receipts)), (10, 10))

    def test_browser_to_designer(self):
        rehearsal = load(DOC.parent / "TransferRehearsal.json")
        candidate = load(DOC.parent / "CandidateBuild.json")
        programs = candidate["direct"]["W08-L12"]["info"]["client"]["binaries"]
        self.assertEqual(rehearsal["F"]["binaries"], rehearsal["G"]["binaries"])
        for sheet, browser, order in (("F", "chromium", ["Fa", "Fb"]), ("G", "firefox", ["Gb", "Ga"])):
            trial = rehearsal[sheet]
            self.assertIs(trial["humanObservation"], False)
            self.assertIs(trial["automaticCredit"], False)
            self.assertEqual((trial["sheet"], trial["browser"]), (sheet, browser))
            for program in ("console", "portal", "dispatcher"):
                self.assertEqual(trial["binaries"][program], programs[program])
            runs = trial["runs"]
            self.assertEqual(list(runs), ["fixed", *order, "replay"])
            self.assertEqual(len({r["id"] for r in runs.values()}), 4)
            self.assertEqual(len({r["receiptSha256"] for r in runs.values()}), 4)
            primary = runs[sheet + "b"]
            for name, run in runs.items():
                repeat = name == "replay"
                plan = expected()[sheet + "b" if repeat else name]
                for field in ("CSNM", "IaF", "heights", "matchesArchive"):
                    self.assertEqual(run[field], plan[field])
                self.assertEqual(run["actor"], "window" if repeat else "browser")
                self.assertEqual(run["replayOf"], primary["id"] if repeat else None)
                self.assertEqual(run["originalReceipt"], primary["receiptSha256"] if repeat else None)
                self.assertEqual(run["trace"] == runs["fixed"]["trace"], plan["matchesArchive"])
            self.assertEqual(runs["replay"]["trace"], primary["trace"])


class TestObservation(unittest.TestCase):
    def test_blank_is_not_a_pass(self):
        self.assertEqual(check_record(PENDING), dict(form="pending", observations=0))
        for rec in (dict(PENDING, status="passed"), dict(PENDING, code="P01"), expected(), dict(PENDING, token="test")):
            with self.assertRaises(ValueError):
                check_record(rec)

    def test_json_duplicate_and_nonfinite(self):
        class FakePath(BytesIO):
            read_bytes = BytesIO.getvalue
        for sample in (b'{"status":"pending","status":"passed"}', b'[NaN]', b'[-Infinity]'):
            with self.assertRaises(ValueError):
                load(FakePath(sample))

    def test_clean_numbers_leave_decision_to_observer(self):
        for sheet in ("F", "G"):
            rec = fixture(sheet)
            old = deepcopy(rec)
            self.assertEqual(check_record(rec), {"form": "recorded", "measurementDifferences": []})
            self.assertEqual(rec, old)

    def test_preserve_unfinished_attempt(self):
        rec = dict(fixture(), firstActionSeconds=None, elapsedSeconds=0, observations=[], measurements=[],
                   prediction=None, refutation=None, quote=None,
                   review=dict(actions="unfinished", explanation="unknown", transfer="undetermined", reason="stopped"))
        self.assertEqual(len(check_record(rec)["measurementDifferences"]), 4)

    def test_no_claim_with_unsatisfied_preconditions(self):
        rec = fixture()
        rec["review"]["transfer"] = "observed"
        self.assertNotIn("passed", check_record(rec))
        for changes in (dict(consent=False), dict(consent=1), dict(code="person"), dict(baseline="reported"),
                        dict(unseen=False), dict(quote=None), dict(prediction=None), dict(refutation=None),
                        dict(observations=rec["observations"][:1]), dict(setup=dict(rec["setup"], isolated=False)),
                        dict(measurements=[]), dict(firstActionSeconds=9), dict(elapsedSeconds=7)):
            with self.subTest(keys=changes.keys()), self.assertRaises(ValueError):
                check_record(dict(rec, **changes))

    def test_window_action_must_follow_primary_action(self):
        rec = fixture()
        rec["review"]["transfer"] = "observed"
        rec["observations"][0]["kind"] = "window"
        rec["observations"][1]["kind"] = "browser"
        with self.assertRaises(ValueError):
            check_record(rec)
        rec["observations"].append(dict(second=8, kind="window", note="fixture"))
        self.assertEqual(check_record(rec)["measurementDifferences"], [])

    def test_assisted_and_revealed(self):
        for kind in ("shown", "hint"):
            rec = fixture()
            rec["observations"].append(dict(second=8, kind=kind, note="fixture"))
            with self.assertRaises(ValueError):
                check_record(rec)
            rec["review"]["actions"] = "assisted"
            check_record(rec)
            rec["review"]["transfer"] = "observed"
            with self.assertRaises(ValueError):
                check_record(rec)

    def test_do_not_silently_replace_a_wrong_result(self):
        for changes, key in [(dict(replayOf="2"), "binding"), (dict(originalReceipt="1"*64), "binding"),
                             (dict(comparison="different"), "binding"), (dict(matchesArchive=True), "matchesArchive"),
                             (dict(CSNM=[0]), "CSNM"), (dict(IaF=[2421]), "IaF"),
                             (dict(origin="browser"), "origin"), (dict(signal=[0, .25, 1, 1, 0]), "signal"),
                             (dict(otherTick=2401), "other"), (dict(timesMs=[.099625, .100125]), "timesMs")]:
            rec = fixture()
            rec["measurements"][3].update(**changes)
            self.assertEqual(check_record(rec)["measurementDifferences"], ["Fb-repeat." + key])
            rec["review"]["transfer"] = "observed"
            with self.assertRaises(ValueError):
                check_record(rec)

    def test_milliseconds_tolerance(self):
        for err, accepted in ((0, True), (.0005, True), (-.0005, True), (.00051, False), (.125, False)):
            rec = fixture("G")
            rec["measurements"][1]["timesMs"][1] += err
            self.assertEqual(not check_record(rec)["measurementDifferences"], accepted)

    def test_unique_roles_receipts_and_typed_values(self):
        for changes in (dict(receipt="1"*64), dict(id="1"), dict(role="fixed"), dict(id="04"), dict(receipt="f"*63),
                        dict(otherHeight=True), dict(otherTick=False), dict(commands=[[800, 1], [3200, .25]]),
                        dict(signal=[0, .25, .25, .25, False]), dict(timesMs=[float("nan"), 100]),
                        dict(matchesArchive=1), dict(comparison="passed"), dict(IaF=[3200])):
            rec = fixture()
            rec["measurements"][3].update(**changes)
            with self.assertRaises(ValueError):
                check_record(rec)

    def test_trace_when_return_follows_edge(self):
        rows = fake_trace()
        self.assertEqual(measure(rows, expected()["Fb"])["CSNM"], [2417])
        with self.assertRaises(ValueError):
            measure(rows[:-1], expected()["Fb"])
        for t, col, value in ((800, 8, 1), (801, 8, 1), (807, 8, 0), (808, 8, .25), (2400, 8, 0),
                              (2417, 4, .000125), (817, 4, 0), (3, 0, .5), (820, 6, 1), (0, 0, float("nan"))):
            changed = list(rows)
            changed[t] = list(rows[t])
            changed[t][col] = value
            with self.assertRaises(ValueError):
                measure(changed, expected()["Fb"])

    def test_equivalence_precision(self):
        rows = fake_trace()
        for col, value, ok in ((3, 1e-14, False), (6, 1e-14, False), (8, 1e-14, False),
                               (0, 1e-12, True), (0, 1.01e-12, False), (5, -.11, False)):
            changed = list(rows)
            changed[0] = list(rows[0])
            changed[0][col] = value
            self.assertEqual(equivalent(changed, rows), ok)


if __name__ == "__main__":
    unittest.main()
