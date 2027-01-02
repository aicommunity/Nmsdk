"""Independent negative cases for the Designer / browser exercise."""
from pathlib import Path
import tempfile
import unittest

from native_method import LESSON, ROUTES, check_run, lesson, verify


class NativeLesson(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = LESSON.read_text(encoding="utf-8-sig")

    def test_exercise(self):
        self.assertEqual(lesson(self.text), ROUTES)

    def test_exchange_of_initiator_and_controller(self):
        wrong = self.text.replace("| А | Проектировщик | Браузер |", "| А | Браузер | Проектировщик |")
        with self.assertRaisesRegex(ValueError, "инициатора"):
            lesson(wrong)

    def test_cancelled_run_yields_no_samples(self):
        for changed in ("| Отменён | 3200 |", "| Завершён | 0 |"):
            with self.assertRaisesRegex(ValueError, "итог"):
                lesson(self.text.replace("| Отменён | 0 |", changed))

    def test_distinct_runs(self):
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaisesRegex(ValueError, "разных номера"):
                verify(Path(work), ["3", "7", "3"])
            with self.assertRaisesRegex(ValueError, "номер расчёта"):
                check_run(Path(work), {}, "7.0", ROUTES[1])

    def test_controller_cannot_be_substituted(self):
        row = dict(id="3", ticks=3200, targetTicks=3200, state="completed",
                   experiment="neuron:variant:Fig5", submission="a", command="b")
        commands = {"a": dict(id="3", request=dict(command="a", action="submit", paused=True,
                                                    experiment=row["experiment"])),
                    "b": dict(id="3", request=dict(command="b", action="resume", id="3"))}
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaisesRegex(ValueError, "источник команды"):
                check_run(Path(work), dict(runs=[row], commands=commands), "3", ROUTES[1])
            commands["b"]["initiatedBy"] = "window"
            commands["b"]["request"]["id"] = "5"
            with self.assertRaisesRegex(ValueError, "другому расчёту"):
                check_run(Path(work), dict(runs=[row], commands=commands), "3", ROUTES[1])


if __name__ == "__main__":
    unittest.main()
