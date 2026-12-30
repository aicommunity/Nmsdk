"""Verify the pause exercise using the archived clock and input pulses."""
from decimal import Decimal
from pathlib import Path
import unittest

from fig5_method import COUNT, HZ, sources

ROOT = Path(__file__).resolve().parents[2]
HEADER = "| Выполнено тактов | Следующий такт | Начало, мс | Конец, мс | Амплитуда 1 | Амплитуда 0,5 |"


def verify(text, rows):
    if text.count(HEADER) != 1:
        raise ValueError("Нужна одна контрольная таблица")
    lines = text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()
    expected = []
    first = next(i for i, row in enumerate(rows) if row[8] != 0.)
    last = next(i for i, row in enumerate(rows[first:], first) if row[8] == 0.)
    midpoint = (first + last) // 2
    if (first, last, last - midpoint) != (800, 808, 4):
        raise ValueError("Длительность первого импульса")
    for n in (0, midpoint, COUNT - 1):
        a = Decimal(rows[n][8])
        expected.append([n, n, Decimal(1000*n)/HZ, Decimal(1000*(n+1))/HZ, a, a/2])
    actual = [[Decimal(c.strip().replace(",", ".")) for c in line.strip("|").split("|")]
              for line in lines[1:]]
    if actual != expected:
        raise ValueError("Проверьте номер следующего такта, время и сигнал после паузы")


class DesignerStepLesson(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = sources(ROOT)
        cls.lesson = (ROOT / "Docs/ResearchPortal/DesignerSteps.md").read_text(encoding="utf-8-sig")

    def test_control_points(self):
        verify(self.lesson, self.rows)

    def test_repeated_or_missed_sample(self):
        for changed in ("804 | 803", "804 | 805", "0 | 1", "3199 | 3200"):
            original = changed.split()[0]
            text = self.lesson.replace(f"| {original} | {original} |", f"| {changed} |")
            with self.assertRaisesRegex(ValueError, "следующего такта"):
                verify(text, self.rows)

    def test_pause_must_not_add_time(self):
        with self.assertRaisesRegex(ValueError, "время"):
            verify(self.lesson.replace("| 100,5 |", "| 110,5 |"), self.rows)

    def test_wrong_signal_or_wrong_last_sample(self):
        for old, new in (("1 | 0,5 |", "1 | 1 |"), ("399,875 | 400", "400 | 400,125")):
            with self.assertRaisesRegex(ValueError, "сигнал"):
                verify(self.lesson.replace(old, new), self.rows)


if __name__ == "__main__":
    unittest.main()
