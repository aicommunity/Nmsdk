"""Verify three additional series against the unchanged Iris2022 acceptance record."""
from copy import deepcopy
import json
import unittest

import iris_protocol as iris
from iris_protocol import fields, require
from test_iris_pilot_lesson import check_session, fingerprint, inputs, measured, SIGNALS
from test_iris_sources_lesson import DOC, encoded, expected_outputs, native_files


def validate(proof):
    report = DOC/"IrisPilotChecks.json"
    baseline = iris.read_json(report, "accepted pilot")
    fields(proof, "extension", status="passed", additionalTo="09.03",
           acceptedPilot=iris.digest(report.read_bytes().replace(b"\r\n", b"\n")))
    require(baseline["pendingAtCutoff"] == ["L12 direct console", "W08 single-command GUI and Chromium"],
            "Unexpected acceptance scope")
    reference = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    console = proof["L12"]
    measured(console, "console", reference)
    inputs(iris.PROFILE, console)
    fingerprint(console["archiveSha256"])
    fingerprint(console["engine"])
    fields(console, "direct", profileSha256=iris.PROFILE_SHA, outputs=expected_outputs(reference["stages"], "\n"))
    pair, evidence = proof["W08"], proof["windowsEvidence"]
    gui, other = pair["native"]["gui"], pair["independent"]
    fields(pair, "paired", status="passed")
    fields(pair["native"], "native", status="passed", checks=936, discardAfterPass=False)
    require(iris.digest(encoded(pair, 2, "\r\n")) == evidence["reportSha256"], "Unexpected Windows report")
    fields(evidence, "package", sources=82, files=190, checks=936)
    for k in ("archiveSha256", "summarySha256"):
        fingerprint(evidence[k])
    for key in ("driver", "console", "portal", "dispatcher"):
        fingerprint(evidence["programs"][key])
    require(evidence["seconds"] > other["elapsed"] and len(evidence["screenshots"]) == 12, "Incomplete pair")
    for name, value in evidence["screenshots"].items():
        fingerprint(value)
        require(value == other["screenshots"].get(name, value), "Wrong browser capture")
    require(set(other["screenshots"]) <= set(evidence["screenshots"]), "Missing browser captures")
    fields(gui, "native measurements", actor="gui", decisions=2100, structures=140, recordsSha256=iris.RECORDS_SHA,
           publishedErrors=iris.PUBLISHED, first61=6, lost51=9, equalTotals=reference["equalTotals"],
           trainingSteps=92, pauses=15, modelSeconds=1460.975)
    checkpoints = proof["checkpoints"]
    require(checkpoints == baseline["gui"]["W08"]["checkpoints"] and
            gui["files"] == native_files(dict(gui, checkpoints=checkpoints), reference), "Different GUI files")
    signal = pair["native"]["signals"]
    fields(signal, "signals", profile="Iris2022", runId=gui["runId"], roundtrips=3,
           decisions=14*150, ticks=1333*(2100+92)+14, positive=sum(s["bits"].count("1") for s in reference["stages"]),
           trainingSteps=92, trainingTicks=92*1333, trainingSeconds=61.318, frequencyHz=2000, inputPulses=5*(92+2100),
           trainingWindowTicks=1333, firstResponseTicks=1334, otherResponseTicks=1333, readoutThreshold=.001)
    fields(signal["sha256"], "native state", **SIGNALS)
    check_session(other, "chromium", reference, iris.read_json(iris.ARCHIVE, "author")["authorRecords"])
    fields(other, "programs", portal=evidence["programs"]["portal"], dispatcher=evidence["programs"]["dispatcher"],
           engineSha256=evidence["programs"]["console"])
    for group, row in (("gui", gui), ("sessions", other)):
        require(row["runId"] not in {x["runId"] for x in baseline[group].values()}, "Reused pilot session")


class SupplementaryIrisSeries(unittest.TestCase):
    def setUp(self):
        self.data = iris.read_json(DOC/"IrisReplicationsEvidence.json", "supplement")

    def test_supplement(self):
        validate(self.data)

    def test_wrong_history(self):
        for fault in ("stage", "archive", "checkpoint", "receipt"):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                data = deepcopy(self.data)
                if fault == "stage":
                    data["L12"]["publishedErrors"][4] += 1
                if fault == "archive":
                    data["L12"]["outputs"]["output_data14.txt"] = "0"*64
                if fault == "checkpoint":
                    data["checkpoints"][7]["checks"] -= 1
                if fault == "receipt":
                    data["W08"]["independent"]["receiptSha256"] = "0"*64
                validate(data)
