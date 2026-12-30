"""Cross-check the two local Fig5 execution paths against the exercise and their independent records."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from dispatch_integration import require

DOC = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal"


def compare(records, text):
    queue = records["NativeQueue"]["validation"]
    background = records["Background"]["validation"]
    native = records["ApplicationRun"]["observed"]
    lab = records["LabControl"]["measurements"]
    reopen = records["Reopen"]["measurements"]
    exits = records["TrainingSave"]["platforms"]
    observed = records["Integration"]["observed"]
    require(queue["designers"] == observed["designers"] == 2, "Нужны два экземпляра")
    require(background["ticks"] == native["steps_per_full_run"] == observed["ticks"] == 3200 and
            background["sample_rate_hz"] == native["sample_rate_hz"] == observed["frequency_hz"] == 8000,
            "Неверная временная шкала")
    require(background["edited"]["amplitude"] == queue["native_start"]["amplitude"] ==
            observed["unsaved_amplitude"] == 0.5 and
            background["later_amplitude"] == observed["later_editor_value"] == 0.75,
            "Снимок подменён поздней редакцией")
    require(background["wrong_gain_completed_ticks"] == observed["invalid_gain_ticks"] == 0 and
            native["project_model_files_unchanged"], "Нет подтверждения сохранности модели")
    traces = observed["full_trace_sha256"]
    require(native["matching_full_trace_sha256"] == traces and traces["original"] != traces["edited"] and
            traces["original"] == background["archive_run_trace_sha256"] ==
            queue["published_browser_start"] == lab["selected_sha256"] and
            traces["edited"] == background["edited"]["sha256"] == queue["native_start"]["sha256"],
            "Не совпали записи одинаковых вариантов")
    require(reopen["refused"] == observed["stale_rejections"] ==
            {"project_changed": 20, "revision_conflict": 10, "channel_changed": 1} and
            reopen["accepted"] == observed["fresh_edits"] == [0.5, 0.375], "Неверная адресация правок")
    require(set(exits) == set(observed["qt_profiles"]) == {"workstation", "W1", "W2", "L1", "L2"},
            "Неполная проверка платформ")
    for run in exits.values():
        archive = run["archive"]
        require(archive["history_entries"] == archive["restored_archives"] == 1 and
                archive["switches"] == 10 and archive["qt_checks"] == 120 and
                [case["exit"] for case in run["cases"]] == ["save", "save", "discard", "discard"],
                "Не подтверждено восстановление после отказа")
    for step in ("второй экземпляр", "амплитуду 0,5", "значение в редакторе на 0,75",
                 "Какой из двух уровней", "Фоновый исполнитель получил 0,5", "3 200 тактов",
                 "8 000 Гц", "два момента времени и семь сигналов"):
        require(step in text, "В задании пропущен шаг " + step)
        text = text.split(step, 1)[1]


class TwoExecutionPaths(unittest.TestCase):
    def setUp(self):
        names = ("NativeQueue", "Background", "ApplicationRun", "LabControl", "Reopen", "TrainingSave", "Integration")
        self.records = {n: json.loads((DOC / (n + "Checks.json")).read_bytes()) for n in names}
        self.text = (DOC / "Integration.md").read_text(encoding="utf-8")

    def test_records(self):
        compare(self.records, self.text)

    def test_counterexamples(self):
        for path, value in (
            ("Background.validation.edited.amplitude", 0.75),
            ("Background.validation.wrong_gain_completed_ticks", 1),
            ("NativeQueue.validation.native_start.sha256", "0" * 64),
            ("ApplicationRun.observed.project_model_files_unchanged", False),
            ("LabControl.measurements.selected_sha256", "a" * 64),
            ("TrainingSave.platforms.L2.archive.history_entries", 2),
            ("Reopen.measurements.refused.channel_changed", 0),
        ):
            changed = deepcopy(self.records)
            *keys, field = path.split(".")
            item = changed
            for key in keys:
                item = item[key]
            item[field] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                compare(changed, self.text)
        with self.assertRaises(ValueError):
            compare(self.records, self.text.replace("получил 0,5", "получил 0,75"))
