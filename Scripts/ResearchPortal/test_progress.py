"""Regression checks for the project ledger. Never write into a real checkout."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import progress


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.doc = Path(self.temp.name)
        self.plan = json.loads((progress.DOC / "plan.json").read_text(encoding="utf-8"))
        self.stages = self.plan["stages"]
        for stage in self.stages:
            stage.pop("accepted", None)
            for check in stage["checks"]:
                check["status"] = "planned"
                check.pop("evidence", None)
        self.first = self.stages[0]
        self.check = self.first["checks"][0]

    def validate(self):
        return progress.validate(self.plan, self.doc)

    def complete_checks(self, stage, *, scope=None, status="passed", revision="a"*40):
        (self.doc / "protocol.md").write_bytes(b"result\r\n")
        content = json.dumps(dict(report="protocol.md", checks=scope or [c["id"] for c in stage["checks"]],
                                  status=status, revision=revision,
                                  report_sha256=hashlib.sha256(b"result\n").hexdigest())).encode()
        (self.doc / "checks.json").write_bytes(content)
        for check in stage["checks"]:
            check.update(status="passed", evidence={
                "file": "checks.json", "sha256": hashlib.sha256(content).hexdigest(), "revision": "a"*40
            })

    def test_changed_attachment(self):
        self.complete_checks(self.first)
        data = self.doc / "table.json"
        data.write_bytes(b"{}\r\n")
        path = self.doc / "checks.json"
        result = json.loads(path.read_bytes())
        result["attachments"] = {data.name: hashlib.sha256(b"{}\n").hexdigest()}
        path.write_bytes(json.dumps(result).encode())
        for check in self.first["checks"]:
            check["evidence"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.validate()
        data.write_bytes(b"[]\n")
        with self.assertRaisesRegex(ValueError, "changed attachment"):
            self.validate()
        data.unlink()
        with self.assertRaisesRegex(ValueError, "missing attachment"):
            self.validate()

    def test_removed_check(self):
        self.first["checks"].pop(2)
        with self.assertRaisesRegex(ValueError, "mandatory check list"):
            self.validate()

    def test_dropped_prerequisite(self):
        self.stages[14]["requires"] = []
        with self.assertRaisesRegex(ValueError, "approved dependencies"):
            self.validate()

    def test_failed_or_wrong_evidence(self):
        for args in ({"scope": ["01.01"]}, {"status": "failed"}, {"revision": "b"*40}):
            with self.subTest(args=args):
                self.complete_checks(self.first, **args)
                with self.assertRaisesRegex(ValueError, "scope|status|revision"):
                    self.validate()

    def test_valid_open_ledger(self):
        self.assertEqual(len(self.validate()), 17)

    def test_duplicate_check(self):
        self.first["checks"].append(self.check)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.validate()

    def test_unknown_dependency(self):
        self.first["requires"] = ["99"]
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.validate()

    def test_cycle(self):
        self.first["requires"] = ["17"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            self.validate()

    def test_missing_stage(self):
        self.stages.pop()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.validate()

    def test_only_agreed_exclusions(self):
        for key in ("12.03", "15.04", "17.01", "17.02"):
            item = dict(id=key, status="skipped", scope="outside-develop2")
            self.assertTrue(progress.deferred(item))
            self.assertFalse(progress.deferred(dict(item, scope="")))
            self.assertFalse(progress.deferred(dict(item, status="failed")))
        for key in ("12.02", "14.03", "15.03", "16.02"):
            self.assertFalse(progress.deferred(dict(id=key, status="skipped", scope="outside-develop2")))

    def test_skip_is_not_acceptance(self):
        self.complete_checks(self.first)
        self.first["accepted"] = True
        self.check.update(status="skipped", reason="no runner")
        with self.assertRaisesRegex(ValueError, "outstanding"):
            self.validate()

    def test_no_reason(self):
        self.check.update(status="blocked")
        self.check.pop("reason", None)
        with self.assertRaisesRegex(ValueError, "explain"):
            self.validate()

    def test_dependencies_before_acceptance(self):
        second = self.stages[1]
        self.complete_checks(second)
        second["accepted"] = True
        with self.assertRaisesRegex(ValueError, "dependency outstanding"):
            self.validate()

    def test_evidence_after_change(self):
        self.complete_checks(self.first)
        self.first["accepted"] = True
        self.validate()
        (self.doc / "protocol.md").write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.validate()

    def test_wrong_report_location(self):
        self.complete_checks(self.first)
        self.check["evidence"]["file"] = "../report.md"
        with self.assertRaisesRegex(ValueError, "missing evidence"):
            self.validate()

    def test_merge_parent_order(self):
        result, target, source = ("a" * 40, "b" * 40, "c" * 40)
        with patch.object(progress, "git", return_value=f"{target} {source}"):
            progress.verify_merge(self.doc, result, target, source)
            with self.assertRaisesRegex(ValueError, "parents"):
                progress.verify_merge(self.doc, result, source, target)
        with patch.object(progress, "git", return_value=target):
            with self.assertRaisesRegex(ValueError, "parents"):
                progress.verify_merge(self.doc, result, target, source)


if __name__ == "__main__":
    unittest.main()
