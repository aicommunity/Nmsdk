"""Check the read-only recovery instructions and optional paired browser evidence."""
import argparse
import json
from pathlib import Path
import re
import sys
import unittest

from dispatch_integration import require, sha
import test_application_lesson
import test_opening_lesson


ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "Docs/ResearchPortal/Recovery.md"
WEB = ROOT / "App/ResearchPortal/web/index.html"
ACTIONS = {
    "Opening.md": ("openCheck",),
    "Saving.md": ("designerReceipt",),
    "ApplicationRun.md": ("designerApplication", "applicationRefresh"),
}
EXPECTED = {
    "opening": {"unreadable status after reload", "known address revalidated after unavailable status",
                "lost reply", "idempotent replay"},
    "save": {"save outcome unknown after commit", "save receipt after reload",
             "one write and one save point", "invalid receipt refused"},
    "application": {"lost start recovered after reload", "browser lost reply",
                    "automatic dialog", "zero-tick cancellation receipt"},
}


def check_instructions(text, page):
    """Match the proposed first actions to the actual controls for each operation."""
    rows = [s for s in text.splitlines() if s.startswith("| [")]
    require(len(rows) == len(ACTIONS), "Нужны три независимых случая")
    for row, (link, names) in zip(rows, ACTIONS.items(), strict=True):
        title, step, evidence = row.strip("|").split("|")
        require(f"]({link})" in title and (PAGE.parent / link).is_file(),
                "Неверная связь с заданием")
        labels = []
        for name in names:
            match = re.search(r'id="' + name + r'"[^>]*>\s*([^<>]+)<', page)
            require(match, "Элемент отсутствует в интерфейсе " + name)
            labels.append(match.group(1).strip())
        require(re.findall("«([^»]+)»", step) == labels, "Проверьте названия и порядок действий")
        require("команд" in evidence and len(evidence.split()) >= 8, "Укажите признаки прежней команды")


def check_results(key, browser, report):
    require(report["status"] == "passed" and report["browser"] == browser and
            EXPECTED[key] <= set(report["checks"]), "Нет подтверждения восстановления в " + browser)


def verify(folder):
    check_instructions(PAGE.read_text(encoding="utf-8-sig"), WEB.read_text(encoding="utf-8-sig"))
    result = {}
    seen = set()
    for browser in ("chromium", "firefox"):
        summary = result[browser] = {}
        for case in EXPECTED:
            directory = folder / (case + "-" + browser)
            path, frames = directory / "results.log", directory / "images"
            report = json.loads(path.read_bytes())
            check_results(case, browser, report)
            seen.add(report["gui_sha256"])
            row = summary[case] = dict(checks=len(report["checks"]), report_sha256=sha(path))
            if case == "opening":
                require(report == json.loads((frames / "open-designer.json").read_bytes()),
                        "Отчёт не относится к сохранённым данным")
                row.update(test_opening_lesson.verify(frames))
            elif case == "application":
                runs = test_application_lesson.verify(frames)
                require(runs["В"]["runId"] == report["cancelled"]["runId"] and
                        runs["В"]["ticks"] == report["cancelled"]["ticks"] and
                        runs["В"]["traceSha256"] == report["cancelled"]["sha256"],
                        "Неверный результат после сверки команды")
                row["recovered_run"] = runs["В"]
                row["pending_sha256"] = sha(next(frames.glob("browser-*-start-pending-after-reload.png")))
                require(runs["А"]["traceSha256"] == summary["opening"]["traceSha256"],
                        "Различаются записи при амплитуде 0,5")
            else:
                row["evidence_sha256"] = {name: sha(frames / "save-recovery" / (name + ".png")) for name in
                                          ("01-save-unknown", "02-save-reloaded", "03-save-recovered")}
    require(len(seen) == 1, "Нужна одна версия Проектировщика")
    return dict(gui_sha256=seen.pop(), browsers=result)


class RecoveryLesson(unittest.TestCase):
    def test_control_labels(self):
        check_instructions(PAGE.read_text(encoding="utf-8-sig"), WEB.read_text(encoding="utf-8-sig"))

    def test_no_new_command_for_lookup(self):
        text = PAGE.read_text(encoding="utf-8-sig")
        for old, new in (("Проверить квитанцию", "Подтвердить запись"),
                         ("Сверить состояние", "Открыть копию Fig5"),
                         ("В окне Проектировщика", "В фоне по снимку")):
            with self.assertRaises(ValueError):
                check_instructions(text.replace(old, new, 1), WEB.read_text(encoding="utf-8-sig"))

    def test_incomplete_or_wrong_browser(self):
        for case, checks in EXPECTED.items():
            report = dict(status="passed", browser="firefox", checks=list(checks))
            check_results(case, "firefox", report)
            with self.assertRaises(ValueError):
                check_results(case, "chromium", report)
            for item in checks:
                with self.assertRaises(ValueError):
                    check_results(case, "firefox", dict(report, checks=list(checks - {item})))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--out", type=Path)
    args, extra = parser.parse_known_args()
    if args.out:
        print(json.dumps(verify(args.out), ensure_ascii=False, indent=2))
    unittest.main(argv=[__file__, *extra])
