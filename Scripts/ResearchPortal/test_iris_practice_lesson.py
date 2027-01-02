"""Bind the read-only browser, command retry and fault-control records to the lesson."""
from copy import deepcopy
import re
import unittest
from uuid import UUID

import iris_order
import iris_protocol as iris
from iris_protocol import require
from test_iris_sources_lesson import DOC


def validate(proof):
    def fingerprint(sha):
        require(isinstance(sha, str) and re.fullmatch("[a-f0-9]{64}", sha), "Missing digest")

    def check_run(run, engine):
        key = run["id"]
        require(key == str(UUID(key)) and key not in seen, "Unexpected or repeated run ID")
        seen.add(key)
        require(run == dict(actor="browser", engineSha256=engine, id=key, partial=0, profileSha256=iris.PROFILE_SHA,
                            receiptSha256=None, stages=[], state="cancelled"), "Unconfirmed cancellation")

    seen = set()
    ref = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    practice = (DOC/proof["report"]).read_bytes().replace(b"\r\n", b"\n")
    require(iris.digest(practice) == proof["report_sha256"], "Practice text was changed")
    numeric = [list(map(int, re.findall(r"\d+", s))) for s in practice.decode().splitlines() if re.match(r"\| \d", s)]
    require(numeric == [[n, obj, int(51 <= obj <= 100), a, b] for n, obj, a, b in iris_order.CHANGES], "Exercise table")
    order = iris_order.verify()
    require(proof["control"] == dict(order, reviewSha256="3a0330156b75a076174a93feff9f6e58e20e68311875c9c8b652fe83e6636b26"),
            "Wrong comparison record")
    require(set(proof["dispatch"]) == {"local", "W08", "W15", "L11", "L12"}, "Missing host")
    for item in proof["dispatch"].values():
        smoke, controls = item["smoke"], item["readback"]
        for report in (smoke, controls):
            require(report["status"] == "passed", "Missing pass")
            for key in ("reportSha256", "portal", "dispatcher"):
                fingerprint(report[key])
        fingerprint(smoke["engine"])
        require(set(smoke["source"]) == set(iris.FILES), "Missing file")
        for file, sha in smoke["source"].items():
            data = (iris.PROFILE / file).read_bytes().replace(b"\r\n", b"\n")
            require(sha in (iris.digest(data), iris.digest(data.replace(b"\n", b"\r\n"))), "Profile mismatch")
        check_run(smoke["cancelled"], smoke["engine"])
        require(controls["starts"] == 0 and controls["synthetic"] is True and controls["partialSnapshots"] == 29,
                "Invalid readback scope")
        require(controls["rejected"] == ["truncated", "extra", "header", "invalidAnswer", "answer51", "sameTotal",
                                        "D", "S", "Model_00.xml", "Parameters_00.xml", "receiptStage", "receiptFile",
                                        "receiptParent", "request", "anchor"], "Missing fault control")
        require(all(controls[k] == smoke[k] for k in ("portal", "dispatcher")), "Mixed controller binaries")
    require(set(proof["browser"]) == {"chromium", "firefox"}, "Browser coverage")
    for engine, cases in proof["browser"].items():
        archive, comparison, delivery = (cases[k] for k in ("archive", "comparison", "delivery"))
        for case, images in ((archive, 5), (comparison, 3), (delivery, 4)):
            require(case["browser"] == engine and case["status"] == "passed", "Wrong browser")
            fingerprint(case["reportSha256"])
            require(len(case["screenshots"]) == images, "Screen coverage")
            for sha in case["screenshots"].values():
                fingerprint(sha)
        require(archive["canonical"] == iris.RECORDS_SHA and archive["responses"] == 2100 and
                archive["structure"] == 140 and archive["skills"] == ["changes", "minimum", "errors", "sample"],
                "Incorrect lesson scope")
        require(archive["rejected"] == ["truncated", "invalidBit", "sameTotal", "structure", "wrongPair",
                                        "wrongTotal", "wrongKind"], "Missing archive control")
        require(not any(url.startswith("/api/") for url in archive["requests"]), "Archive depends on the dispatcher")
        values = [dict(stage=s["stage"], chart=s["errors"], total=s["errors"], published=s["errors"],
                       fp=s["fp"], fn=s["fn"], D=s["D"], S=s["S"],
                       responses=[str(s["response51"]), str(s["response61"])]) for s in ref["stages"]]
        require(archive["stages"] == values, "Browser displayed different stages")
        require(comparison["changes"] == order["changes"] and comparison["compared"] == 2100 and
                comparison["recordsSha256"] == order["recordsSha256"], "Wrong control display")
        require(delivery["synthetic"] == dict(changedAnswers=2, changedStructure=2, changedTotals=0),
                "Incorrect same-total control")
        host = proof["dispatch"]["local"]["smoke"]
        require(all(delivery[k] == host[k] for k in ("portal", "dispatcher", "engine")), "Mixed browser binaries")
        check_run(delivery["run"], delivery["engine"])
        start, again, cancel = delivery["messages"]
        key = delivery["run"]["id"]
        fingerprint(delivery["queue"])
        require(start == again == dict(command=key, action="irisStart", after="", queue=delivery["queue"]) and
                cancel == dict(command=cancel["command"], action="irisCancel", id=key, queue=delivery["queue"]) and
                key == delivery["id"] and cancel["command"] != key, "Retry changed job")


class IrisPractice(unittest.TestCase):
    def setUp(self):
        self.data = iris.read_json(DOC/"IrisPracticeEvidence.json", "exercise")

    def test_browser_and_dispatcher(self):
        validate(self.data)

    def test_damaged_records(self):
        for mutate in (lambda d: d["dispatch"]["L12"]["readback"]["rejected"].remove("sameTotal"),
                       lambda d: d["browser"]["firefox"]["delivery"]["messages"][1].update(after="wrong"),
                       lambda d: d["browser"]["chromium"]["archive"]["stages"][7].update(responses=["0", "1"]),
                       lambda d: d["browser"]["chromium"]["comparison"]["changes"].pop(),
                       lambda d: d["dispatch"]["W15"]["smoke"]["cancelled"].update(state="completed")):
            obj = deepcopy(self.data)
            mutate(obj)
            with self.assertRaises(ValueError):
                validate(obj)


if __name__ == "__main__":
    unittest.main()
