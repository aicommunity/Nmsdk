"""Verify the learner's three-way comparison against the Fig5 archive and the run report."""
from decimal import Decimal
import json
from pathlib import Path
import re
import unittest

from fig5_method import HZ, sources

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "Docs/ResearchPortal"
HEADER = "| Такт | Начало такта, мс | Исходный Fig5 | Принятый снимок | Прогноз после правки |"


def verify(document, rows, evidence):
    if document.count(HEADER) != 1:
        raise ValueError("Разделите исходный сигнал, принятый снимок и прогноз")
    lines = document.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()
    expected = []
    for i in range(1, len(rows)):
        if rows[i-1][8] != rows[i][8]:
            expected.extend((i-1, i))
    observed = []
    scale = [Decimal(str(x)) for x in (evidence["clean"]["amplitude"], evidence["edited"]["amplitude"],
                                       evidence["later_amplitude"])]
    if scale != [1, Decimal("0.5"), Decimal("0.75")]:
        raise ValueError("Изменились условия практического задания")
    for line in lines[1:]:
        cells = [x.strip() for x in line.strip("|").split("|")]
        if len(cells) != 5 or any(not re.fullmatch(r"\d+(?:,\d+)?", x) for x in cells):
            raise ValueError("Проверьте значения в таблице")
        index, time_ms, *outputs = [Decimal(x.replace(",", ".")) for x in cells]
        i = int(index)
        if i != index or not 0 <= i < len(rows) or time_ms * HZ != i * 1000:
            raise ValueError("Ошибка времени такта")
        if outputs != [Decimal(rows[i][8]) * factor for factor in scale]:
            raise ValueError("Перепутаны амплитуды или границы импульса")
        observed.append(i)
    if observed != expected:
        raise ValueError("Нужны обе границы каждого импульса")


class BackgroundExample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = sources(ROOT)
        cls.lesson = (DOCS / "Background.md").read_text(encoding="utf-8-sig")
        cls.conditions = json.loads((DOCS / "BackgroundChecks.json").read_bytes())["validation"]

    def test_archive_snapshot_and_prediction(self):
        verify(self.lesson, self.rows, self.conditions)

    def test_later_edit_cannot_replace_the_snapshot(self):
        with self.assertRaisesRegex(ValueError, "амплитуды"):
            verify(self.lesson.replace("| 1 | 0,5 | 0,75 |", "| 1 | 0,75 | 0,5 |"),
                   self.rows, self.conditions)

    def test_missing_end_or_wrong_clock(self):
        for changed in (self.lesson.replace("| 2408 | 301 | 0 | 0 | 0 |", ""),
                        self.lesson.replace("| 808 | 101 |", "| 808 | 101,125 |")):
            with self.assertRaisesRegex(ValueError, "времени|границы"):
                verify(changed, self.rows, self.conditions)


if __name__ == "__main__":
    unittest.main()
