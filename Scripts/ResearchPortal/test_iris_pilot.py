"""Small controls for long-run verification. No Qt process or solver is started."""
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

import iris_measure
import iris_native
import iris_pilot
import iris_protocol as iris


def store(path, obj):
    path.write_bytes(iris_pilot.canonical(obj))
    return iris.digest(path.read_bytes())


class NativeLog(unittest.TestCase):
    def setUp(self):
        names = ["primary", "first-answer"] + [f"stage{i:02}" for i in range(1, 15)]
        self.log = ["published "+s for s in names] + ["ok archived responses"]*3 + ["PASS"]

    def test_exact_qt_exit(self):
        self.assertFalse(iris_native.events(self.log)["discardAfterPass"])
        self.assertTrue(iris_native.events(self.log+["ok discard in test copy"])["discardAfterPass"])

    def test_missing_stage_dialog_or_clipped_label(self):
        for bad in (self.log[1:], self.log[:-2]+["PASS"], self.log+["PASS"], self.log+["FAIL"],
                    ["CLIP applyDelay"]+self.log, ["message unknown"]+self.log, self.log[::-1]):
            with self.assertRaises(ValueError):
                iris_native.events(bad)


class BrowserRecord(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        key = str(uuid4())
        self.job = self.root/"workspace/iris2022"/key
        project = self.job/"Iris2022"
        project.mkdir(parents=True)
        for name in iris.FILES:
            (project/name).write_bytes((iris.PROFILE/name).read_bytes())
        rows = iris.read_json(iris.ARCHIVE, "archive")["authorRecords"]
        for file, stage in zip(iris_measure.NAMES, rows):
            counts = "\t".join(map(str, stage["D"]+stage["S"]))+"\t"
            text = "\n".join([iris_measure.HEADER, counts, iris_measure.RESPONSES, *stage["bits"], ""])
            (project/file).write_bytes(text.encode())
        ref = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
        data = iris_measure.console(project, ref)
        cmd = dict(action="irisStart", after="", command=key, queue="a"*64)
        req = dict(command=cmd, createdMs="123", actor="browser", engineSha256="b"*64,
                   inputs=data["inputs"], profileSha256=iris.PROFILE_SHA, seconds=1462, version=1)
        sha = store(self.job/"request.json", req)
        store(self.job/"started.json", dict(requestSha256=sha))
        store(self.job.parent/"latest.json", dict(id=key, requestSha256=sha))
        receipt = store(self.job/"receipt.json", dict(files=data["outputs"], requestSha256=sha, stages=rows,
                                                     state="completed", version=1, partial=0, id=key))
        run = dict(actor="browser", id=key, engineSha256="b"*64, partial=0, profileSha256=iris.PROFILE_SHA,
                   receiptSha256=receipt, stages=rows, state="completed")
        images = {name: store(self.root/name, {"example": name}) for name in iris_pilot.SHOTS}
        self.report = dict(browser="chromium", id=key, queue="a"*64, messages=[cmd, cmd], elapsed=10,
                           engine="b"*64, portal="c"*64, dispatcher="d"*64, status="passed",
                           run=run, screenshots=images)
        self.file = self.root/"iris-browser.json"
        store(self.file, self.report)

    def test_browser_retry_and_command_identity(self):
        self.assertEqual(iris_pilot.check_session(self.root)["channel"], "chromium")
        for mutation in (dict(messages=self.report["messages"][:1]), dict(engine="f"*64), dict(queue="e"*64),
                         dict(id=str(uuid4())), dict(screenshots={}), dict(run=dict(self.report["run"], partial=1))):
            store(self.file, dict(self.report, **mutation))
            with self.assertRaises(ValueError):
                iris_pilot.check_session(self.root)

    def test_duplicate_run_even_if_current_row_matches(self):
        duplicate = self.job.parent/str(uuid4())
        duplicate.mkdir()
        store(duplicate/"request.json", {})
        with self.assertRaisesRegex(ValueError, "additional submission"):
            iris_pilot.check_session(self.root)

    def test_anchor_and_receipt(self):
        for file in (self.job.parent/"latest.json", self.job/"receipt.json", self.job/"started.json"):
            data = file.read_bytes()
            file.write_bytes(data+b" ")
            if file.name == "receipt.json":
                with self.assertRaisesRegex(ValueError, "receiptSha256"):
                    iris_pilot.check_session(self.root)
                # With the new hash the noncanonical receipt must still fail.
                run = dict(self.report["run"], receiptSha256=iris.digest(file.read_bytes()))
                store(self.file, dict(self.report, run=run))
            with self.assertRaisesRegex(ValueError, file.name):
                iris_pilot.check_session(self.root)
            file.write_bytes(data)
            store(self.file, self.report)


if __name__ == "__main__":
    unittest.main()
