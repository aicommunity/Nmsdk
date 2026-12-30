"""Cross-check a training exercise against the observed decisions in two Qt tests."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import unittest

from dispatch_integration import require

LESSON = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal/TrainingSave.md"
CASES = (
    ("settings", "Внешняя правка порога до 0,016", "Восстановить настройки и сохранить", 44),
    ("patterns", "Внешняя правка первого входа с 0,01 до 0,05 с", "Восстановить паттерны и сохранить", 44),
    ("detached", "Открыт Fig5", "Отказаться от старой правки", 32),
    ("reopened", "После Fig5 снова открыт тот же Iris2022", "Отказаться от старой правки", 33),
)


def exercise(text):
    preface, table = text.split("| Событие | Порог в черновике | Первая попытка записи | Действие в проверке |")
    for item in ("отключите автосохранение", "0,014", "0,015", "«Отмена»", "сохраните обе версии отдельно"):
        require(item in preface, "Пропущено условие " + item)
        preface = preface.split(item, 1)[1]
    require("исходный набор и протокол публикации" in text, "Не разделены учебная копия и научное воспроизведение")
    lines = table.strip().split("\n\n", 1)[0].splitlines()[1:]
    require([[v.strip() for v in s.strip("|").split("|")] for s in lines] ==
            [[event, "0,015", "Отказ", decision] for _, event, decision, _ in CASES],
            "Проверьте судьбу черновика и различите конфликт на диске и смену проекта")
    require("В истории появляется одна запись" in table and "Архивы результатов записываются отдельно" in table,
            "Различайте запись в историю проекта и архивы результатов")


def verify(documents, training):
    require(documents["status"] == training["status"] == "passed", "Нужны оба прогона")
    driver = training["driver_sha256"]
    require(re.fullmatch("[a-f0-9]{64}", driver) and driver == documents["driver_sha256"], "Разные драйверы")
    log = documents["native"]
    require(log[-1:] == ["OK PASS"] and all(item.startswith("OK ") for item in log), "Неполная проверка")
    important = ("invalid interface XML refused before publication", "03-appeared", "04-restore",
                 "save XML and opaque bytes together", "06-replaced", "07-restore", "08-removed",
                 "09-restore", "retry joint commit with an empty file", "10-reopen",
                 "new opening has no document registration")
    indices = [log.index("OK " + name) for name in important]
    require(indices == sorted(indices), "Нарушена последовательность")
    for start, end in ((1, 2), (4, 5), (6, 7)):
        block = log[indices[start] + 1:indices[end]]
        for fact in ("registration cannot adopt an external change", "joint save refused",
                     "ordinary save refused", "configuration save refused", "live edit and opening retained"):
            require(block.count("OK " + fact) == 1, "Не подтверждён отказ " + fact)
    expected = [{"case": key, "qt_checks": size, "exit": "save" if "сохранить" in action else "discard"}
                for key, _, action, size in CASES]
    require(training["cases"] == expected, "Иное решение по черновику или неполный прогон")
    return {"document_checks": len(log), "exit_checks": sum(c["qt_checks"] for c in expected),
            "restored_saves": 2, "discarded_after_switch": 2}


def recheck(documents, training):
    result = verify(documents, training)
    rejected = 0
    for index in range(len(CASES)):
        changed = deepcopy(training)
        row = changed["cases"][index]
        row["exit"] = "discard" if row["exit"] == "save" else "save"
        try:
            verify(documents, changed)
        except ValueError:
            rejected += 1
    for fact in ("OK invalid interface XML refused before publication", "OK configuration save refused",
                 "OK joint save refused", "OK live edit and opening retained", "OK PASS"):
        changed = deepcopy(documents)
        changed["native"].remove(fact)
        try:
            verify(changed, training)
        except ValueError:
            rejected += 1
    require(rejected == 9, "Принята искажённая запись")
    return dict(result, negative_controls=rejected)


class TrainingSaveLesson(unittest.TestCase):
    def test_decisions(self):
        exercise(LESSON.read_text(encoding="utf-8"))

    def test_unsafe_instructions(self):
        text = LESSON.read_text(encoding="utf-8")
        for old, new in (("обе версии отдельно", "одну версию"), ("0,015 | Отказ", "0,016 | Отказ"),
                         ("Отказаться от старой правки", "Восстановить настройки и сохранить"),
                         ("исходный набор и протокол публикации", "учебный набор"),
                         ("одна запись", "две записи")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                exercise(text.replace(old, new))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("documents", type=Path)
    parser.add_argument("training", type=Path)
    args = parser.parse_args()
    exercise(LESSON.read_text(encoding="utf-8"))
    print(json.dumps(recheck(json.loads(args.documents.read_bytes()), json.loads(args.training.read_bytes()))))
