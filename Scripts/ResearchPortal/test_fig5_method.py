"""Developer controls for Fig5. Synthetic changes affect only copies in memory."""
from pathlib import Path
import unittest

import fig5_method as method

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = """<article>
<h1>Бахшиев и Демчева, 2022. Рисунок 5</h1>
<p>Архивный расчёт. На интервале [105, 200] мс найдите максимум потенциала.
Время отсчёта соответствует концу такта. Потенциал безразмерный.</p>
<p>Общий стимул. Gain у IaF — 1, у CSNM — 0,3.</p>
<p>Различие нельзя объяснить одной лишь обратной связью.</p></article>"""


class Fig5Method(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = method.sources(ROOT)
        cls.result = method.analyse(cls.rows)
        cls.config = [(ROOT / method.PROJECT / f).read_text(encoding="utf-8-sig")
                      for f in ("project.ini", "Model_00.xml", "Parameters_00.xml")]

    def test_reference(self):
        self.assertEqual(self.result["delta_IaF_minus_CSNM_ms"], 1.375)
        method.check_measurements(self.result, ["114,250", "115.625"])

    def test_shift_hidden_by_correct_difference(self):
        # Reading the start of both ticks preserves the difference.
        with self.assertRaisesRegex(ValueError, "CSNM"):
            method.check_measurements(self.result, [114.125, 115.5])

    def test_global_peaks_seconds_and_wrong_order(self):
        for values in ((302.125, 302.5), (.11425, .115625), (115.625, 114.25), (114.25, float("nan"))):
            with self.subTest(values=values), self.assertRaises(ValueError):
                method.check_measurements(self.result, values)

    def test_inclusive_bounds_and_first_equal_peak(self):
        rows = [list(r) for r in self.rows]
        rows[838][2] = rows[1600][2] = 2
        rows[1599][2] = 1
        self.assertEqual(method.peak(rows, 2)["index"], 1599)
        rows[839][2] = 1
        self.assertEqual(method.peak(rows, 2)["index"], 839)

    def test_shifted_grid_and_bad_input(self):
        for index, col, value in ((913, 1, .114125), (807, 8, 0), (913, 2, float("nan"))):
            rows = [list(r) for r in self.rows]
            rows[index][col] = value
            with self.subTest(index=index), self.assertRaises(ValueError):
                method.analyse(rows)

    def test_only_one_connection(self):
        ini, model, parameters = self.config
        with self.assertRaisesRegex(ValueError, "стимул"):
            method.configuration(ini, model.replace(">IaF</Connector>", ">CSNM</Connector>"), parameters)

    def test_inconsistent_gain_either_layer(self):
        for index in (1, 2):
            config = self.config.copy()
            config[index] = config[index].replace(">0.3</Gain>", ">1</Gain>")
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "Gain"):
                method.configuration(*config)

    def test_wrong_grid_in_configuration(self):
        ini, model, parameters = self.config
        with self.assertRaisesRegex(ValueError, "GlobalTimeStep"):
            method.configuration(ini.replace(">8000</GlobalTimeStep>", ">4000</GlobalTimeStep>"),
                                 model, parameters)

    def test_material_allows_variants(self):
        method.material(EXAMPLE)
        method.material(EXAMPLE.replace("Общий стимул", "Одинаковый вход")
                        .replace("Gain у IaF — 1, у CSNM — 0,3", "Gain = 1 для IaF и 0.3 для CSNM")
                        .replace("[105, 200]", "от 105 до 200"))

    def test_pilot_page(self):
        method.material((ROOT / "App/ResearchPortal/web/index.html").read_text(encoding="utf-8-sig"))

    def test_guide_cannot_conceal_an_incorrect_task(self):
        # A separate help paragraph with correct values must not cover an error on the task card.
        page = f'''<section id="fig5"><aside aria-labelledby="taskTitle">
            В пределах 105–200 мс выберите максимум по концу такта.</aside></section>
            <section id="help">{EXAMPLE}</section>
            <dialog id="source">{EXAMPLE}
            3 200 тактов при 8 кГц за 400 мс. Импульсы по 1 мс в 100 и 300 мс.
            Берём первое достижение максимума. <a href="{method.DOI}">Источник</a></dialog>'''
        method.material(page)
        for old, new in (("105–200 мс", "105–400 мс"), ("по концу", "по началу"),
                         ("8 кГц", "4 кГц"), ("3 200", "3 201"), ("300 мс", "301 мс"),
                         (method.DOI, "missing"), ("первое достижение", "последнее достижение")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                method.material(page.replace(old, new))

    def test_material_missing_or_wrong(self):
        for old, new in (("мс", "с"), ("200]", "400]"), ("концу", "началу"),
                         ("безразмерный", "в мВ"), ("Общий стимул", "Разные стимулы"),
                         ("IaF — 1, у CSNM — 0,3", "IaF — 0,3, у CSNM — 1"),
                         ("Архивный расчёт", "<script>Архивный расчёт</script>"),
                         ("нельзя объяснить", "объясняется"), ("2022", "2021")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                method.material(EXAMPLE.replace(old, new))


if __name__ == "__main__":
    unittest.main()
