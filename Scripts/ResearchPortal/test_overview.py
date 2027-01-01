"""Test counts, dependencies, links, and non-mutation of the progress ledger."""
from copy import deepcopy
import json
import unittest

import overview
import progress


class Overview(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((progress.DOC / "plan.json").read_bytes())

    def test_published_summary_matches_ledger(self):
        index = progress.validate(self.plan)
        page = overview.render(index)
        self.assertEqual(page, (progress.DOC / "Progress.md").read_text(encoding="utf-8"))
        self.assertEqual(set(overview.STATUS), progress.STATES)
        for stage in index.values():
            for check in stage["checks"]:
                if check["status"] == "passed":
                    record = json.loads((progress.DOC / check["evidence"]["file"]).read_bytes())
                    self.assertIn("](" + record["report"] + ")", page)
                else:
                    self.assertIn("**" + check["id"] + "**", page)

    def test_reports_with_the_same_suffix(self):
        names = ("Transfer.md", "ActualTransfer.md", "EditionTransfer.md")
        text = f"См. {names[0]}, {names[1]} и {names[2]}."
        linked = overview.link_reports(text, progress.DOC)
        for name in names:
            self.assertEqual(linked.count(f"]({name})"), 1)
        self.assertEqual(overview.link_reports(linked, progress.DOC), linked)
        other = r"UnknownTransfer.md Extra-Transfer.md Transfer.md.old old/Transfer.md old\Transfer.md"
        self.assertEqual(overview.link_reports(other, progress.DOC), other)

    def test_passed_checks_do_not_imply_acceptance(self):
        stages = self.plan["stages"]
        for stage in stages:
            stage.pop("accepted", None)
            for check in stage["checks"]:
                check["status"] = "planned"
                check.pop("reason", None)
                check.pop("evidence", None)
        first = stages[0]
        first["title"] = "Таблица | результат"
        index = progress.validate(self.plan)
        saved = deepcopy(index)
        page = overview.render(index)
        self.assertEqual(index, saved)
        self.assertIn("**0 из 17 этапов**", page)
        self.assertIn("**0 из 52 проверок**", page)
        self.assertIn(r"Таблица \| результат", page)
        self.assertIn("завершить этапы 10, 11, 12, 13.", page)
        for item in first["checks"]:
            item.update(status="passed", evidence={"file": "BaselineChecks.json"})
        page = overview.render(index)
        self.assertIn("**0 из 17 этапов**", page)
        self.assertIn("**4 из 52 проверок**", page)
        self.assertIn("Решение о приёмке", page)
        self.assertEqual(page.count("](Baseline.md)"), 1)


if __name__ == "__main__":
    unittest.main()
