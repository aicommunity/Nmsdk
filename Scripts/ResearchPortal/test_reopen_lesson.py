"""Recheck each request and native observation in a Designer reopening exercise."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import unittest

from designer_integration import edit, valid_uuid, verify_state
from desktop_integration import uint64
from dispatch_integration import read, require
from reopen_designer import pending

LESSON = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal/Reopen.md"
HEADER = "| Событие | Номер канала с генератором | Амплитуда в памяти | Амплитуда в файле А |"
ROWS = [
    ["Возврат к А", "0", "1", "1"],
    ["Правка из портала", "0", "0,5", "1"],
    ["Вставка пустого канала", "1", "0,5", "1"],
    ["Повторная сверка и правка", "1", "0,375", "1"],
]


def exercise(text):
    require(text.count(HEADER) == 1, "Нужна таблица с положением генератора")
    buttons = ["«Сбросить ввод»", "«Закрыть»", "«Параметры»"]
    for button in buttons:
        require(button in text, "Не хватает шага " + button)
        text = text.split(button, 1)[1]
    require(HEADER in text, "Проверьте, как сбросить ввод перед повторным выбором")
    lines = text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()[1:]
    require([[s.strip() for s in line.strip("|").split("|")] for line in lines] == ROWS,
            "Сверьте положение генератора и значение в файле")


def verify(data):
    s = data["states"]
    opening = ("neighbour", "original", "peer", "returned", "fresh")
    require(data["status"] == "passed" and set(s) == set(opening) | {"added", "restored", "edited", "shifted", "result"},
            "Неполная последовательность")
    a, other = s["original"], s["neighbour"]
    for field in ("pid", "id"):
        require(uint64(a[field]) and uint64(other[field]) and a[field] != other[field] and
                all(x[field] == a[field] for k, x in s.items() if k != "neighbour"),
                "Проверьте адрес Проектировщика")
    for name in opening:
        verify_state(s[name], 1, False)
    tokens = [s[name][k] for name in opening for k in ("project", "revision")]
    tokens += [s[name]["channels"][0]["channel"] for name in opening]
    tokens += [s[name]["revision"] for name in ("added", "restored", "edited", "shifted", "result")]
    tokens += [s["added"]["channels"][1]["channel"], s["shifted"]["channels"][0]["channel"]]
    require(len(set(tokens)) == len(tokens) and all(valid_uuid(t) for t in tokens), "Повтор адреса или редакции")
    for name, old, index in (("added", "fresh", 1), ("shifted", "edited", 0)):
        rows = [dict(s[old]["channels"][0], index=1-index)]
        rows.insert(index, dict(channel=s[name]["channels"][index]["channel"], index=index, amplitude=None))
        require(s[name] == dict(s[old], dirty=True, revision=s[name]["revision"], channels=rows),
                "При вставке изменена модель генератора")
    require(s["restored"] == dict(s["fresh"], revision=s["restored"]["revision"]),
            "Удаление пустого канала затронуло исходный")
    verify_state(s["edited"], 0.5, True, s["restored"])
    empty, moved = s["shifted"]["channels"]
    require(s["result"] == dict(s["shifted"], revision=s["result"]["revision"],
                                channels=[empty, dict(moved, amplitude=0.375)]), "Изменён другой канал")

    expected = []
    for stage, source in (("peer", "original"), ("returned", "original"),
                          ("returned", "peer"), ("unobserved", "returned")):
        expected.extend((stage, cmd, "project_changed") for cmd in pending(s[source]))
    removed = dict(edit(s["added"], 0.75), channel=s["added"]["channels"][1]["channel"])
    expected.append(("removed", removed, "channel_changed"))
    for stage, source in (("restored", "fresh"), ("shifted", "edited")):
        expected.extend((stage, cmd, "revision_conflict") for cmd in pending(s[source]))
    require(data["refusals"] == dict(project_changed=20, channel_changed=1, revision_conflict=10)
            and len(data["refused"]) == len(expected) == 31 and len(data["accepted"]) == 2,
            "Неверное число команд")
    for item, (stage, cmd, error) in zip(data["refused"], expected):
        command = item["request"]["command"]
        address = {} if cmd["action"] == "submit" else dict(version=1, id=a["id"], pid=a["pid"])
        require(item == dict(stage=stage, request=dict(cmd, command=command),
                             response=dict(ok=False, error=error, **address)), "Неверный отказ " + stage)
        tokens.append(command)
    for item, old, new, amplitude in zip(data["accepted"], ("restored", "shifted"), ("edited", "result"), (0.5, 0.375)):
        command = item["request"]["command"]
        require(item == dict(request=dict(edit(s[old], amplitude), channel=moved["channel"], command=command),
                             response=dict(s[new], command=command, applied=amplitude, replayed=False)),
                "Проверьте квитанцию новой правки")
        tokens.append(command)
    require(len(set(tokens)) == len(tokens) and all(valid_uuid(t) for t in tokens), "Повтор команды")
    native = data["native"]
    require(all(line.startswith("OK ") for line in native) and native[-1] == "OK PASS"
            and native.count("OK fresh opening through Designer") == 4 and
            [s.split()[-1] for s in native if s.startswith("OK native amplitude ")] ==
            ["1"] * 8 + ["0.5", "0.5", "0.375"], "Нет подтверждения изменения в модели")
    return dict(refused=data["refusals"], accepted=[i["response"]["applied"] for i in data["accepted"]],
                qt_checks=len(native))


def corruptions(data):
    changes = [
        (("states", "peer", "project"), data["states"]["original"]["project"]),
        (("states", "fresh", "revision"), data["states"]["returned"]["revision"]),
        (("states", "result", "channels", 0, "amplitude"), 0.375),
        (("states", "shifted", "channels", 1, "index"), 0),
        (("states", "neighbour", "pid"), data["states"]["original"]["pid"]),
        (("refused", 4, "request", "paused"), False),
        (("refused", 16, "response", "error"), "revision_conflict"),
        (("refused", 20, "request", "channel"), data["states"]["result"]["channels"][1]["channel"]),
        (("accepted", 0, "response", "replayed"), True),
        (("accepted", 1, "request", "command"), data["accepted"][0]["request"]["command"]),
        (("native", -2), "OK native amplitude 0.5"),
    ]
    for keys, value in changes:
        candidate = deepcopy(data)
        target = candidate
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        try:
            verify(candidate)
        except ValueError:
            continue
        raise ValueError(f"Принята неверная запись {keys}")
    return len(changes)


class TestReopeningLesson(unittest.TestCase):
    def test_move(self):
        exercise(LESSON.read_text(encoding="utf-8-sig"))

    def test_leave_unsubmitted_input(self):
        with self.assertRaises(ValueError):
            exercise(LESSON.read_text(encoding="utf-8-sig").replace("«Сбросить ввод»", "«Применить»"))

    def test_same_index(self):
        with self.assertRaises(ValueError):
            exercise(LESSON.read_text(encoding="utf-8-sig").replace("пустого канала | 1 |", "пустого канала | 0 |"))

    def test_unintended_write(self):
        with self.assertRaises(ValueError):
            exercise(LESSON.read_text(encoding="utf-8-sig").replace("0,375 | 1 |", "0,375 | 0,375 |"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--negative", action="store_true")
    args = parser.parse_args()
    exercise(LESSON.read_text(encoding="utf-8-sig"))
    values = [verify(read(path)) for path in args.reports]
    require(all(v == values[0] for v in values), "Расхождение между прогонами")
    n = corruptions(read(args.reports[0])) if args.negative else 0
    print(json.dumps(dict(status="passed", exports=len(values), rejected=n, **values[0]), indent=2))
