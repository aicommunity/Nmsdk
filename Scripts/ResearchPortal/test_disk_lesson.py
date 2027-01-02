"""Check the worked example against the published Fig5 input and both sample boundaries."""
from decimal import Decimal
from pathlib import Path
import re
import unittest

from fig5_method import HZ, sources

ROOT = Path(__file__).resolve().parents[2]
TICKS = (799, 800, 807, 808)


def table(document):
    header = "| Такт | Начало t0, мс | Конец t1, мс | Исходный проект | Копия |"
    if document.count(header) != 1:
        raise ValueError("Укажите обе границы такта и единицы времени")
    lines = document.split(header)[1].strip().split("\n\n", 1)[0].splitlines()
    result = []
    for line in lines[1:]:
        cells = [s.strip() for s in line.strip("|").split("|")]
        if len(cells) != 5 or any(not re.fullmatch(r"[0-9]+(?:,[0-9]+)?", v) for v in cells):
            raise ValueError("Проверьте значения в строке " + line)
        result.append(tuple(Decimal(s.replace(",", ".")) for s in cells))
    return result


class ProjectVersions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = sources(ROOT)
        cls.lesson = (ROOT / "Docs/ResearchPortal/Disk.md").read_text(encoding="utf-8-sig")

    def test_pulse_boundaries_and_versions(self):
        actual = table(self.lesson)
        self.assertEqual(tuple(row[0] for row in actual), TICKS)
        for i, (_, start, end, original, copy) in zip(TICKS, actual):
            with self.subTest(tick=i):
                reference = self.rows[i]
                self.assertEqual(start * HZ, i * 1000)
                self.assertEqual(end * HZ, (i + 1) * 1000)
                self.assertAlmostEqual(float(start), 1000 * reference[0])
                self.assertAlmostEqual(float(end), 1000 * reference[1])
                self.assertEqual(original, Decimal("0.5") * Decimal(reference[8]))
                self.assertEqual(copy, Decimal("0.75") * Decimal(reference[8]))


if __name__ == "__main__":
    unittest.main()
