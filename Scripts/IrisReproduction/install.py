"""Prepare explicit, opt-in reproductions. Never overwrite the original trained neuron."""

import json
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np
from check import base, run
from inverse import mean
from profiles import inactive
from transfer import author, delays, fronts, truth

root = base.parent / "StructuralTraining/Catalog/Profiles"


def stimuli(path, times):
    # Older console readers check EOF before extraction. A trailing line break
    # would start an extra presentation. Match iris-mean serialization exactly.
    lines = [" ".join(f"{value:.8f}" for value in row) for row in times]
    assert len(lines) == 150
    (path / "input_data.txt").write_bytes("\n".join(lines).encode("ascii"))


def write_profiles():
    compat = root / "Mean4"
    if not compat.exists():
        inactive(compat)
    (compat / "README.md").write_text(
        """# Средний паттерн Iris № 51 и № 61. Контроль старой загрузки

Эта конфигурация воспроизводит результат NeuroModeler 1dc2879785. Она предназначена для диагностики и не описывает авторский эксперимент 2022 года.

В сохранённой структуре 22 возбуждающих синапса на первой ветви. В прежней сборке только первые четыре передавали сигнал. Теперь у синапсов 5–22 на Dendrite1_12 явно выключено свойство Activity. На остальных ветвях работают все синапсы.

В режиме распознавания без перестройки структуры за 101 с при частоте расчёта 2000 Гц и пороге 0,0115 нейрон проверяет 150 объектов. Положительный класс занимает строки 51–100. Ожидается 2 ложных срабатывания и 7 пропусков. Оба исходных примера пропускаются. Для сравнения можно открыть штатную конфигурацию iris-mean с 22 работающими синапсами и сопоставить результаты по объектам.

Сброс допустим. Перестройка или дообучение могут изменить набор синапсов. Для повторной проверки откройте исходную конфигурацию заново.
""",
        encoding="utf8",
    )
    for n, r in enumerate(author(), 1):
        path = root / f"Stage{n:02}"
        path.mkdir(exist_ok=True, parents=True)
        for f in ("project.ini", "Interface.xml"):
            shutil.copyfile(base / "learner-mean" / f, path / f)
        shutil.copyfile(base / "iris-mean/input_data.txt", path / "input_data.txt")
        for f in ("Model_00.xml", "Parameters_00.xml"):
            doc = ET.parse(base / "learner-mean" / f)
            node = doc.find("Model/Components/Subject/Parameters")
            for name, value in {
                "DendriteLength": " ".join(map(str, r["D"])),
                "NumSynapse": " ".join(map(str, r["S"])),
                "IsNeedToTrain": 0,
                "ExperimentMode": 1,
                "ExperimentNum": 1,
                "LTZThreshold": 0.0115,
                "InputPattern": (path / "input_data.txt")
                .read_text()
                .splitlines()[50]
                .replace(" ", "\n"),
            }.items():
                node.find(name).text = str(value)
            doc.write(path / f, encoding="utf-8")
        errors = sum(int(b) != v for b, v in zip(r["bits"], truth))
        (path / "README.md").write_text(
            f"""# Структура после этапа {n} обучения № 51 → № 61

Архивные данные для этапа {n} содержат длины дендритов {" ".join(map(str, r["D"]))} и числа синапсов {" ".join(map(str, r["S"]))}. В авторской записи на этой структуре получено {errors} ошибок из 150. Её индивидуальные ответы доступны в сравнении.

Здесь из этих двух векторов строится нейрон на современных компонентах. Распознавание начинается с нулевого времени без предшествующих этапов обучения. Параметры мембран, задержки и сопротивления заимствованы из контрольной серии NeuroModeler. Это частичная реконструкция. В файле 2022 года этих параметров нет.

За 101 с модельного времени при 2000 Гц и пороге 0,0115 предъявляются все 150 объектов. Положительные примеры второго класса занимают строки 51–100. Можно сопоставить ответы № 51 и № 61 с авторской записью и выяснить, какие решения изменились при сохранении размеров структуры. Для исследования самого обучения доступен эксперимент epoch-51-61.
""",
            encoding="utf8",
        )
        # Centre of a tick keeps a transformed front away from floating-point boundaries.
        dest = root / f"Lag{n:02}"
        dest.mkdir(exist_ok=True, parents=True)
        for name in (
            "Model_00.xml",
            "Parameters_00.xml",
            "Interface.xml",
            "project.ini",
        ):
            shutil.copyfile(path / name, dest / name)
        t0 = ((n - 1) * 155 + 5) * 1333 + n
        ticks = fronts(t0, delays.round(4), 1333) + np.array(r["D"])
        adjusted = (ticks - 0.5) / 2000 - 0.1
        assert np.array_equal(fronts(0, adjusted), ticks)
        stimuli(dest, adjusted)
        (dest / "README.md").write_text(
            f"""# Этап {n}. Реконструкция времени передачи

Размеры соответствуют архивным данным для этапа {n}. Для сравнения со штатной моделью доступен вариант Stage{n:02} с исходными задержками. Эта версия проверяет гипотезу о распространении возбуждения на один сегмент за такт в старой реализации.

Задержки округлены до четырёх знаков в секундах. Сетку фронтов рассчитываем с окном 1333 такта, начиная с такта {t0}. Для ветви длины D стимул сдвинут ещё на D тактов. Такое смещение воспроизводит дополнительное время передачи до сомы только в задаче распознавания единичного импульса. Оно не восстанавливает потенциалы отдельных сегментов.

Файл input_data.txt содержит преобразованные входы. Преобразование общее для всех объектов, классы и ответы при его построении не используются. Порог 0,0115. Обучение выключено. Через 101 с можно сравнить все 150 решений с авторскими, в архиве {errors} ошибок. Условия реконструкции выбраны после анализа результатов, поэтому совпадение не доказывает идентичность исходной программы.
""",
            encoding="utf8",
        )
    result = mean()
    path = root / "Mean2022"
    path.mkdir(exist_ok=True, parents=True)
    for name in ("Interface.xml", "project.ini"):
        shutil.copyfile(root / "Stage06" / name, path / name)
    for name in ("Model_00.xml", "Parameters_00.xml"):
        doc = ET.parse(root / "Stage06" / name)
        node = doc.find("Model/Components/Subject/Parameters")
        for tag, k in [("DendriteLength", "D"), ("NumSynapse", "S")]:
            node.find(tag).text = " ".join(map(str, result[k]))
        node.find("InputPattern").text = "\n".join(
            map(str, (delays[50] + delays[60]) / 2)
        )
        doc.write(path / name, encoding="utf-8")
    ticks = fronts(0, delays.round(4), 1333) + np.array(result["D"])
    shifted = (ticks - 0.5) / 2000 - 0.1
    assert np.array_equal(fronts(0, shifted), ticks)
    stimuli(path, shifted)
    (path / "README.md").write_text(
        """# Средний паттерн Iris № 51 и № 61. Реконструкция 2022 года

В статье приведены 20 ошибок. В авторских материалах для второго класса указаны 98 % верных срабатываний и 19 % ложных. Индивидуальные ответы и векторы структуры для среднего паттерна не найдены.

Для каждой длины выбрано число синапсов, которое приближает максимум к отклику калибровочного входа. Затем оценивается момент максимума при дополнительной задержке в один такт на сегмент. Ближайшие к калибровке ветви дают длины 12 16 11 12 1 и числа синапсов 22 27 21 22 1. Для исходных объектов № 51 и № 61 тот же способ даёт размеры из первого и последнего этапов архива.

Используются реконструированные фронты с округлением задержек до четырёх знаков в секундах, периодом 1333 такта и сдвигом на длину ветви. Файл input_data.txt содержит преобразованные задержки. Это проверка распознавания при заданной структуре. Интегрирование современное, шаг 0,5 мс, порог 0,0115, длительность 101 с.

Можно сопоставить 19 ложных срабатываний и 1 пропуск с обычной конфигурацией iris-mean и диагностической Mean4. Совпадение числа ошибок и их распределения по классам не устанавливает тождество решений по отдельным объектам.
""",
        encoding="utf8",
    )

    # The editor must show the exact shifted test inputs from input_data.txt.
    # Preserve the unmodified training target as a separate sample.
    for dest in [path, *sorted(root.glob("Lag??"))]:
        pattern = ET.parse(dest / "Model_00.xml").findtext(".//InputPattern")
        rows = [
            {
                "id": "mean" if dest == path else "51",
                "pattern": list(map(float, pattern.split())),
                "role": 0,
                "split": 0,
            }
        ]
        rows[0]["class"] = "2"
        for i, x in enumerate(np.loadtxt(dest / "input_data.txt")):
            rows.append(
                {
                    "id": "51-test" if i == 50 and dest != path else str(i + 1),
                    "class": str(i // 50 + 1),
                    "pattern": x.tolist(),
                    "role": 0,
                    "split": 2,
                }
            )
        data = {"schema": "pulse.patterns/1", "units": "s", "dataset": rows}
        (dest / "patterns.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8"
        )


if __name__ == "__main__":
    write_profiles()
    for profile in sys.argv[1:]:
        data = run(
            "head",
            (
                "final-"
                if profile == "Mean2022" or profile.startswith("Lag")
                else "test-"
            )
            + profile,
            101 if profile.startswith("Lag") or profile == "Mean2022" else 0.69,
            src=root / profile,
        )
        if profile.startswith("Lag"):
            ref = list(author())[int(profile[3:]) - 1]
            assert data["stages"][0]["bits"] == ref["bits"]
        if profile == "Mean2022":
            assert data["stages"][0]["bits"] == mean()["bits"]
        if profile.startswith("Stage"):
            ref = list(author())[int(profile[5:]) - 1]
            assert data["stages"][0]["graph"] == ref["D"] + ref["S"]
