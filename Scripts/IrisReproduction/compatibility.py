"""Generate and validate the native, cold-start Iris studies. Run from Nmsdk."""

import argparse
import csv
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from author_data import author
from check import base, getexe, run, sha, work

root = Path("Bin/Configs/StructuralTraining/Catalog/Profiles")
cases = {
    "Iris2022": (2, 4, 1462),
    "IrisOrder": (1, 4, 1463),
    "IrisCurrent": (0, 4, 1480),
    "IrisMean2022": (2, 5, 129),
}
texts = {
    "Iris2022": (
        "Iris № 51 → № 61. Воспроизведение обучения 2022 года",
        "Сначала нейрон изучает № 51. На этапе 6 ожидаются длины 11, 16, 13, 14, 1 и числа синапсов 21, 27, 24, 25, 1. В этот момент оба паттерна вызывают ответ. С этапа 9 реакция на № 51 исчезает. На этапе 14 две первые ветви завершают коррекцию длины. Ожидается совпадение 14 структур и 2100 ответов с архивом, минимум в 8 ошибок на этапе 6 и 43 ошибки на этапе 14.",
    ),
    "IrisOrder": (
        "Iris № 51 → № 61. Влияние порядка обхода",
        "Сомы вычисляются первыми, затем сегменты от сомы к входу. При неизменных задержках и окне 1334 такта ожидаются все 14 архивных структур и 2095 совпадений из 2100 ответов. Различия сосредоточены на этапах 2, 6, 11 и 14. На шестом этапе ожидается 9 ошибок. На четырнадцатом одинаковая сумма ошибок скрывает различие на двух объектах.",
    ),
    "IrisCurrent": (
        "Iris № 51 → № 61. Современный порядок",
        "Ветвь вычисляется от входа к соме. При обучении № 51 второй и четвёртый дендриты становятся на сегмент длиннее, чем при историческом обходе. Можно сопоставить промежуточные размеры с архивом и выяснить, когда расходятся решения о возврате к предыдущей длине.",
    ),
    "IrisMean2022": (
        "Средний паттерн Iris № 51 и № 61. Обучение и распознавание",
        "Нейрон обучается среднему арифметическому исходных задержек двух объектов. Можно сопоставить результат со схемой последовательного дообучения. В публикации указаны 20 ошибок. По долям ответов из авторских материалов это 19 ложных срабатываний и 1 пропуск. Индивидуальные ответы авторов для среднего паттерна неизвестны. Для сравнения с расчётом на заданной структуре доступна отдельная конфигурация Mean2022.",
    ),
}


def generate(name):
    mode, protocol, limit = cases[name]
    seq = protocol == 4
    src = base / "learner-51"
    rows = (base / "epoch-51-61/input_data.txt").read_text("ascii").splitlines()
    assert len(rows) == 150 and all(len(row.split()) == 5 for row in rows)
    first, second = [rows[i].split() for i in [50, 60]]
    if not seq:
        first = [
            format((float(a) + float(b)) / 2, ".17g") for a, b in zip(first, second)
        ]
    for file in ("project.ini", "Interface.xml"):
        yield file, (src / file).read_bytes()
    yield "input_data.txt", (base / "epoch-51-61/input_data.txt").read_bytes()
    for file in ("Model_00.xml", "Parameters_00.xml"):
        doc = ET.parse(src / file)
        p = doc.find("Model/Components/Subject/Parameters")
        p.find("InputPattern").text = "\n".join(first)
        p.find("CalculateMode").text = "1"
        p.find("ExperimentMode").text = "1"
        p.find("ExperimentNum").text = str(protocol)
        ET.SubElement(
            p, "HistoricalCompatibility", p.find("ExperimentNum").attrib
        ).text = str(mode)
        if seq:
            ET.SubElement(
                p, "AdditionalInputPattern", p.find("InputPattern").attrib
            ).text = "\n".join(second)
        ET.indent(doc, space="\t")
        yield file, ET.tostring(doc.getroot(), encoding="utf-8") + b"\n"
    title, description = texts[name]
    schedule = (
        "После самостоятельного обучения № 51 начинаются этапы дообучения № 61. Каждый этап включает одно предъявление с разрешённым изменением длин и четыре с фиксированными длинами, затем проверку 150 объектов."
        if seq
        else "После самостоятельного обучения среднему паттерну нейрон проверяет 150 объектов без изменения структуры."
    )
    method = [
        "Современный порядок, полная точность и окно 1334 такта.",
        "Исторический порядок, полная точность и окно 1334 такта.",
        "Реконструкция 2022 года. Сначала рассчитываются сомы, затем ветви от сомы к источнику. Задержки округляются в момент предъявления до 0,0001 с, окно составляет 1333 такта. Это условия, восстановленные по архиву. Их историческая уникальность не доказана.",
    ][mode]
    yield (
        "README.md",
        f"""# {title}

{description}

## Условия

{method} Обучение начинается с одного сегмента и одного синапса на каждом из пяти входов. Калибровочный вход идёт последним. Шаг 0,5 мс, частота предъявления 1,5 Гц, пороги 100 и 0,0115. Положительные примеры занимают строки 51–100. Исходный файл содержит все 150 строк без сдвига фронтов или округления.

{schedule}

## Повторение

Во вкладке «Сравнение» можно пройти один этап, предъявить один проверочный объект или запустить «Контроль в консоли». «Обучить» выполняет всю серию. «Итерация» во время обучения продвигает расчёт до конца очередного предъявления. Для повторного запуска доступна команда «Сначала».

Протокол NNeuronLearner {protocol}, HistoricalCompatibility = {mode}. Для отдельной копии в NeuroModelerConsole предусмотрен лимит {limit} модельных секунд. Выходные файлы output_dataN.txt содержат длины, числа синапсов и ответы в порядке Iris. Лимит включает запас времени.

[Публикация 2022 года](https://doi.org/10.1088/1742-6596/2388/1/012036)
""".encode(),
    )


def prepare(write=False):
    for name in cases:
        for file, data in generate(name):
            dst = root / name / file
            if write:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
            assert dst.read_bytes().replace(b"\r\n", b"\n") == data.replace(
                b"\r\n", b"\n"
            ), dst


def verify(name, stages):
    refs = list(author())
    assert len(stages) == (1 if name == "IrisMean2022" else 14)
    assert all(len(e["bits"]) == 150 and len(e["graph"]) == 10 for e in stages)
    if name == "IrisMean2022":
        assert (stages[0]["fp"], stages[0]["fn"]) == (19, 1)
        assert stages[0]["graph"] == [12, 16, 11, 12, 1, 22, 27, 21, 22, 1]
        return
    same = sum(e["graph"] == ref["D"] + ref["S"] for e, ref in zip(stages, refs))
    diff = [
        (i, j)
        for i, (e, ref) in enumerate(zip(stages, refs), 1)
        for j, (a, b) in enumerate(zip(e["bits"], ref["bits"]), 1)
        if a != b
    ]
    print(name, same, "stages match,", len(diff), "answers differ", diff[:6])
    if name == "IrisCurrent":
        assert same == 0
    else:
        assert same == 14
        assert diff == (
            []
            if name == "Iris2022"
            else [(2, 60), (6, 134), (11, 62), (14, 62), (14, 96)]
        )


def checked_run(name, seconds, src):
    installed = sha(Path("Bin/Platform/Win/NeuroModelerConsole.exe"))
    assert sha(getexe("head")) == installed, (
        "Use a fresh IRIS_WORK directory for this build"
    )
    actual = run("head", name, seconds, save=False, src=src)
    assert actual["sha"] == installed and actual["exit"] == 0
    return actual


def short_series():
    # Keep one test object after each stage. The absolute time and therefore
    # individual recognition decisions can differ from a full protocol.
    with Path("Reports/StructTrainClassic/EremenkoTraining/structures.csv").open(
        encoding="utf-8-sig"
    ) as stream:
        measured = list(csv.DictReader(stream))
    for name, control in [
        ("IrisOrder", "order"),
        ("IrisCurrent", "modern"),
        ("Iris2022", "hist"),
    ]:
        dest = work / "quick" / name
        shutil.copytree(root / name, dest, dirs_exist_ok=True)
        dataset = dest / "input_data.txt"
        dataset.write_bytes(dataset.read_bytes().splitlines()[-1])
        actual = checked_run(name + "-short", 74, dest)
        rows = [r for r in measured if r["run"] == control]
        assert len(rows) == len(actual["stages"]) == 14
        for row, stage in zip(rows, actual["stages"], strict=True):
            target = list(map(int, (row["D"] + " " + row["S"]).split()))
            assert stage["graph"] == target, (
                name,
                row["stage"],
                stage["graph"],
                target,
            )
            assert len(stage["bits"]) == 1
        print(name, "14 end-of-stage structures verified")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--write", action="store_true")
    cli.add_argument(
        "--short",
        action="store_true",
        help="All three variants with one recognition object per stage.",
    )
    cli.add_argument("--console", nargs="+", choices=list(cases))
    args = cli.parse_args()
    prepare(args.write)
    if args.short:
        assert "IRIS_WORK" in os.environ
        short_series()
    for name in args.console or []:
        assert "IRIS_WORK" in os.environ, (
            "Use a new IRIS_WORK directory for a fresh run"
        )
        data = checked_run(name, cases[name][2], root / name)
        verify(name, data["stages"])
