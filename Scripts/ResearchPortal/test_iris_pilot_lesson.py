"""Reconstruct every console file, native checkpoint and controller receipt in the Iris2022 pilot."""
from copy import deepcopy
import re
import unittest
from uuid import UUID

import iris_order
import iris_pilot
import iris_protocol as iris
from iris_protocol import fields, require
from test_iris_sources_lesson import DOC, expected_outputs, native_files

SIGNALS = {"traces.bin": "7867dfcd41b3f99cce21464fe42e222f81470afa6e3e55311a5bbc319687e6d0",
           "iris-traces.bin": "4c6b128b182e4650d9280a6198dd8f3709445fdf5f86c973866a92266898ee53"}


def fingerprint(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "Missing digest")


def inputs(folder, row):
    require(set(row["inputs"]) == set(iris.FILES), "Missing input")
    for name in iris.FILES:
        data = (folder/name).read_bytes().replace(b"\r\n", b"\n")
        require(row["inputs"][name] in (iris.digest(data), iris.digest(data.replace(b"\n", b"\r\n"))),
                f"{name}: wrong input")


def measured(row, actor, ref):
    fields(row, "coverage", actor=actor, recordsSha256=iris.RECORDS_SHA, decisions=2100, structures=140,
           publishedErrors=iris.PUBLISHED, first61=6, lost51=9, equalTotals=ref["equalTotals"])
    require(type(row["elapsed"]) in (int, float) and row["elapsed"] > 0, "Invalid runtime")
    if actor != "browser":
        fields(row, "exit", exitCode=0)
        fingerprint(row["summarySha256"])


def check_session(row, name, ref, records):
    measured(row, "browser", ref)
    fields(row, "session", channel=name, profileSha256=iris.PROFILE_SHA,
           outputs=expected_outputs(ref["stages"], "\r\n"))
    for key in ("queue", "portal", "dispatcher", "engineSha256", "reportSha256"):
        fingerprint(row[key])
    inputs(iris.PROFILE, row)
    uid = row["runId"]
    require(uid == str(UUID(uid)) and re.fullmatch("[1-9][0-9]{0,18}", row["createdMs"]), "Invalid run")
    if name == "http":
        require(row["after"] == str(UUID(row["after"])) and row["after"] != uid, "Previous cancellation")
    else:
        require(row["after"] == "" and set(row["screenshots"]) == set(iris_pilot.SHOTS), "Browser evidence")
        for value in row["screenshots"].values():
            fingerprint(value)
    command = dict(action="irisStart", after=row["after"], command=uid, queue=row["queue"])
    request = dict(actor="browser", createdMs=row["createdMs"], command=command, engineSha256=row["engineSha256"],
                   inputs=row["inputs"], profileSha256=iris.PROFILE_SHA, seconds=1462, version=1)
    digest = iris.digest(iris_pilot.canonical(request))
    require(digest == row["requestSha256"], "Session request")
    receipt = dict(files=row["outputs"], id=uid, partial=0, requestSha256=digest, stages=records,
                   state="completed", version=1)
    require(iris.digest(iris_pilot.canonical(receipt)) == row["receiptSha256"], "Session receipt")


def check_gui(row, name, ref, points):
    measured(row, "gui", ref)
    fields(row, "GUI", trainingSteps=92, offscreen=True, pauses=15, modelSeconds=1460.975,
           discardAfterPass=name == "L12", layoutWarnings=7 if name == "L11" else 0)
    fingerprint(row["driver"])
    require(row["checkpoints"] == points and row["files"] == native_files(row, ref), "GUI checkpoints")
    require(row["checks"] >= 936 and abs(row["trainingSeconds"]-61.318) < 1e-8, "Incomplete GUI study")
    require(set(row["screenshots"]) == {n+".png" for n in
            ("work", "primary", "first-answer", "stage01", "stage06", "stage09", "stage14")}, "GUI images")
    for value in row["screenshots"].values():
        fingerprint(value)
    trace = row["trace"]
    positive = sum(s["bits"].count("1") for s in ref["stages"])
    fields(trace, "signals", profile="Iris2022", runId=row["runId"], roundtrips=3, inputPulses=5*(92+2100),
           trainingSteps=92, positive=positive, decisions=2100, trainingTicks=92*1333,
           ticks=(92+2100)*1333+14, trainingSeconds=61.318, modelSeconds=1460.975, frequencyHz=2000,
           trainingWindowTicks=1333, firstResponseTicks=1334, otherResponseTicks=1333, readoutThreshold=.001)
    fields(trace["sha256"], "binary data", **SIGNALS)
    fingerprint(trace["sha256"]["experiment.json"])


def validate(proof):
    fields(proof, "scope", checks=["09.03"], status="passed", protocol=4, compatibility=2,
           profileSha256=iris.PROFILE_SHA, recordsSha256=iris.RECORDS_SHA)
    suite = proof["regression"]
    fingerprint(suite["testLogSha256"])
    fields(suite, "workstation", unitTests=297)
    require(len(set(suite["tests"])) == suite["ctest"] == len(suite["tests"]) == 135, "Incomplete CTest run")
    require({"ResearchPortal.Iris2022.Recovery", "ResearchPortal.Server.IrisBridge",
             "ResearchPortal.Iris2022.Protocol", "ResearchPortal.Iris2022.Readback",
             "ResearchPortal.Iris2022.Http", "ResearchPortal.Iris2022.Run.chromium",
             "ResearchPortal.Iris2022.Run.firefox", "ResearchPortal.Iris2022.Order.chromium",
             "ResearchPortal.Iris2022.Order.firefox", "ResearchPortal.Verifiers",
             "ResearchPortal.Ledger"} <= set(suite["tests"]), "Missing regression case")
    require(proof["pendingAtCutoff"] == ["L12 direct console", "W08 single-command GUI and Chromium"],
            "Additional experiments must be reported separately")
    ref = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    source = iris.read_json(DOC/"IrisSourcesChecks.json", "sources")
    records = iris.read_json(iris.ARCHIVE, "author records")["authorRecords"]
    require(set(proof["direct"]) == {"W08", "W15", "L11"}, "Direct console coverage")
    require(proof["direct"]["W15"] == source["consoleWindows"], "Prior console data changed")
    for name, row in proof["direct"].items():
        measured(row, "console", ref)
        fingerprint(row["engine"])
        inputs(iris.PROFILE, row)
        fields(row, "file hashes", profileSha256=iris.PROFILE_SHA,
               outputs=expected_outputs(ref["stages"], "\n" if name.startswith("L") else "\r\n"))
    require(set(proof["sessions"]) == {"http", "chromium", "firefox"}, "Independent full runs")
    require(len({s["runId"] for s in proof["sessions"].values()}) == 3, "Duplicate series")
    for name, row in proof["sessions"].items():
        check_session(row, name, ref, records)
    require(set(proof["gui"]) == {"local", "W08", "L11", "L12"}, "GUI coverage")
    require(len({g["runId"] for g in proof["gui"].values()}) == 4, "Duplicate native data")
    require(proof["gui"]["W08"]["files"] == source["guiWindows"]["files"], "Prior GUI data changed")
    for name, row in proof["gui"].items():
        check_gui(row, name, ref, source["guiWindows"]["checkpoints"])
    require(set(proof["layout"]) == {"W15", "L11", "L12"}, "Layout coverage")
    for name, row in proof["layout"].items():
        fields(row, name, labelsClipped=0, decisions=150, trainingSteps=27)
        require(row["runId"] not in [g["runId"] for g in proof["gui"].values()], "Partial run counted twice")
        for value in row["files"].values():
            fingerprint(value)
        fingerprint(row["driver"])
        fingerprint(row["summarySha256"])
    contrast = proof["contrast"]
    order = iris_order.verify()
    rows = iris_order.control_rows(iris.read_json(iris_order.RUNS, "controls"), ref["stages"])
    fields(contrast, "IrisOrder", host="W15", exitCode=0, seconds=1463, engine=proof["direct"]["W15"]["engine"],
           outputs=expected_outputs(rows, "\r\n"), **{k: order[k] for k in (
               "profileSha256", "recordsSha256", "changes", "errors", "equalResponses", "equalStructure")})
    inputs(iris_order.ORDER, contrast)
    fingerprint(contrast["summarySha256"])
    fingerprint(contrast["controlSha256"])
    require(contrast["elapsed"] > 0, "No IrisOrder execution evidence")
    text = (DOC/proof["report"]).read_text(encoding="utf-8")
    captures = iris.read_json(DOC/"IrisPracticeEvidence.json", "screenshots")
    for picture, digest in (("IrisStage06.png", proof["gui"]["L12"]["screenshots"]["stage06.png"]),
                            ("IrisOrder14.png", captures["browser"]["chromium"]["comparison"]["screenshots"]["order-1360.png"])):
        require(f"(Images/{picture})" in text and iris.digest((DOC/"Images"/picture).read_bytes()) == digest,
                "Figure differs from the verified screenshot")
    sixth = ref["stages"][5]
    fields(sixth, "figure 1", response51=1, response61=1, fp=3, fn=5)
    fields(proof["gui"]["L12"]["checkpoints"][7], "figure 1 checkpoint", stage=6, checks=900, errors=8, state="paused")
    descriptions = re.findall(r"^!\[(.+?)\]\(Images/[^)]+\)$", text, flags=re.MULTILINE)
    require(len(descriptions) == 2 and "после 900 ответов" in descriptions[0] and
            "На этапе 6 получены три ложных отклика и пять пропусков" in descriptions[0], "GUI caption")
    for n in (62, 96):
        pair = f"№ {n} показано {rows[-1]['bits'][n-1]} → {records[-1]['bits'][n-1]}"
        require(pair in descriptions[1], "IrisOrder comparison caption")
    grid = []
    for label, bits in (("Iris2022", records[-1]["bits"]), ("IrisOrder", rows[-1]["bits"])):
        false = (bits[:50]+bits[100:]).count("1")
        miss = bits[50:100].count("0")
        grid.append(f"| {label} | {false} | {miss} | {false+miss} | {bits[61]} | {bits[95]} |")
    require([line for line in text.splitlines() if line.startswith("| Iris")] == grid, "Object comparison")
    fp = sum(s["fp"] for s in ref["stages"])
    fn = sum(s["fn"] for s in ref["stages"])
    require((fp, fn, fp+fn, 14*50-fn+fp) == (201, 168, 369, 733), "Pooled totals")
    for fragment in ("733 положительных", "1 367 отрицательных", "пропущено 168", "201 ложный", "равно 369"):
        require(fragment in text, "Explanation of repeated measurements")
    for name in ("IrisVerification.md", "IrisStorage.md", "IrisStorageEvidence.json", "IrisPractice.md",
                 "IrisPracticeEvidence.json", "IrisSources.md", "IrisSourcesChecks.json"):
        require(proof["attachments"].get(name) == iris.digest((DOC/name).read_bytes().replace(b"\r\n", b"\n")),
                "Missing or changed "+name)


class IrisPilotLesson(unittest.TestCase):
    def setUp(self):
        self.proof = iris.read_json(DOC/"IrisPilotChecks.json", "pilot")

    def test_scientific_evidence(self):
        validate(self.proof)

    def test_mixed_receipts_and_wrong_native_traces(self):
        for mutation in (lambda p: p["sessions"]["firefox"].update(receiptSha256=p["sessions"]["http"]["receiptSha256"]),
                         lambda p: p["gui"]["L12"]["trace"].update(positive=732),
                         lambda p: p["gui"]["local"]["trace"].update(firstResponseTicks=1333),
                         lambda p: p["direct"]["L11"]["outputs"].pop("output_data14.txt"),
                         lambda p: p["contrast"].update(outputs=p["direct"]["W15"]["outputs"]),
                         lambda p: p["layout"]["L11"].update(labelsClipped=1)):
            case = deepcopy(self.proof)
            mutation(case)
            with self.assertRaises(ValueError):
                validate(case)


if __name__ == "__main__":
    unittest.main()
