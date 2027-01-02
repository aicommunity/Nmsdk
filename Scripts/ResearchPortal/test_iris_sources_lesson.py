"""Recreate the recorded Iris2022 file hashes from the verified reference, without a running solver."""
from copy import deepcopy
import json
import re
import unittest

import iris_measure as measurement
import iris_protocol as iris
import iris_sources

DOC = iris.ROOT / "Docs/ResearchPortal"


def encoded(value, indent=4, newline="\n"):
    text = json.dumps(value, ensure_ascii=False, indent=indent, sort_keys=indent == 4)+"\n"
    return text.replace("\n", newline).encode("utf-8")


def expected_outputs(stages, newline):
    result = {}
    for i, stage in enumerate(stages, 1):
        values = "\t".join(map(str, stage["D"]+stage["S"]))+"\t"
        text = newline.join([measurement.HEADER, values, measurement.RESPONSES, *stage["bits"], ""])
        result[f"output_data{i}.txt"] = iris.digest(text.encode("utf-8"))
    return result


def native_files(run, reference):
    stages = []
    for row in reference["stages"]:
        stages.append({"epoch": row["stage"], "51": row["response51"], "61": row["response61"],
                       "D": row["D"], "S": row["S"], "bits": list(map(int, row["bits"])),
                       "errors": row["errors"], "fp": row["fp"], "fn": row["fn"]})
    progress = dict(version=1, protocol=4, compatibility=2, profile="Iris2022",
                    runId=run["runId"], checkpoints=run["checkpoints"])
    files = {"progress.json": progress, "observed.json": stages,
             "training.json": iris.read_json(iris.CONTROL, "control")["training"]}
    return {name: iris.digest(encoded(data)) for name, data in files.items()}


def validate(proof):
    ref = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    source = proof["sourceCheck"]
    require = iris.require
    require(proof["checks"] == ["09.01", "09.02"] and proof["status"] == "passed", "Scope")
    require(source["status"] == "passed" and source["newRun"] is False, "Archival record")
    require(iris.digest(encoded(source, 2, "\r\n")) == proof["sourceReportSha256"], "Source report")
    require(source["publication"] == dict(doi="10.1088/1742-6596/2388/1/012036", page=5, table=1,
            sha256=iris_sources.PDF_SHA, publishedErrors=iris.PUBLISHED, meanPatternErrors=20), "Article")
    require(source["website"]["authorOrigin"] == iris_sources.ORIGIN and
            set(source["website"]["members"]) == {iris_sources.AUTHOR, iris_sources.CONTROL} and
            source["reconstructionSha256"] == iris.CONTROL_SHA, "Supplementary data")
    require(source["stages"] == [dict(stage=s["stage"], fp=s["fp"], fn=s["fn"], total=s["errors"])
                                 for s in ref["stages"]], "Classification errors")
    table = (DOC / proof["report"]).read_text(encoding="utf-8")
    rows = [list(map(int, re.findall(r"\d+", line))) for line in table.splitlines() if re.match(r"\| \d", line)]
    require(rows == [[s[k] for k in ("stage", "errors", "fp", "fn", "response51", "response61")]
                     for s in ref["stages"]], "Report table")
    direct, gui = proof["consoleWindows"], proof["guiWindows"]
    for row in (source, direct, gui):
        iris.fields(row, "coverage", decisions=2100, structures=140, recordsSha256=iris.RECORDS_SHA)
    for row, actor in ((gui, "gui"), (direct, "console")):
        iris.fields(row, "measurement", actor=actor, exitCode=0, publishedErrors=iris.PUBLISHED,
                    equalTotals=ref["equalTotals"], first61=6, lost51=9)
        require(row["elapsed"] > 0 and re.fullmatch(r"[a-f0-9]{64}", row["summarySha256"]), actor)
    require(source["profileSha256"] == direct["profileSha256"] == iris.PROFILE_SHA, "Wrong profile")
    require(direct["outputs"] == expected_outputs(ref["stages"], "\r\n"), "Wrong console output")
    require(set(direct["inputs"]) == set(iris.FILES), "Missing input")
    for path, digest in direct["inputs"].items():
        raw = (iris.PROFILE/path).read_bytes().replace(b"\r\n", b"\n")
        require(digest in (iris.digest(raw), iris.digest(raw.replace(b"\n", b"\r\n"))), "Wrong input")
    iris.fields(gui, "native", trainingSteps=92, pauses=15, roundTrips=3, offscreen=True)
    require(gui["files"] == native_files(gui, ref), "Wrong GUI record")
    points = gui["checkpoints"]
    require(len(points) == 16 and [p["state"] for p in points] == ["paused"]*15+["complete"], "Pauses")
    require([p["checks"] for p in points] == [0, 1]+list(range(150, 2101, 150)), "Progress")
    require(points[1]["firstBit"] == 0 and points[-1]["modelSeconds"] == 1460.975 and
            abs(points[-1]["trainingSeconds"]-61.318) < 1e-8, "Clocks")
    for point, stage in zip(points[2:], ref["stages"]):
        iris.fields(point, "native checkpoint", history=22+5*stage["stage"], primaryIterations=22,
                    **{k: stage[k] for k in ("stage", "errors", "fp", "fn", "response51", "response61")})


class IrisSourceLesson(unittest.TestCase):
    def setUp(self):
        self.proof = iris.read_json(DOC/"IrisSourcesChecks.json", "Iris checks")

    def test_two_independent_measurements(self):
        validate(self.proof)

    def test_wrong_output_and_missing_pause(self):
        for mutate in (lambda p: p["consoleWindows"]["outputs"].pop("output_data6.txt"),
                       lambda p: p["guiWindows"]["checkpoints"].pop(9),
                       lambda p: p["sourceCheck"].update(newRun=True),
                       lambda p: p["guiWindows"]["files"].update({"observed.json": "0"*64})):
            obj = deepcopy(self.proof)
            mutate(obj)
            with self.assertRaises(ValueError):
                validate(obj)


if __name__ == "__main__":
    unittest.main()
