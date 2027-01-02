"""Verify the lab control exercise, its receipts, Qt checkpoints and the two native recordings."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import unittest

from designer_integration import valid_uuid, verify_state
from desktop_integration import uint64
from dispatch_integration import read, require
from lab_control import address, validate
from test_lab_lesson import recordings

LESSON = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal/LabControl.md"
HEADER = "| Действие | Где подана команда | Подтверждённое состояние | Число тактов |"
TABLE = [
    ["Первый шаг", "Программа", "Пауза", "1"],
    ["Следующий шаг", "Портал", "Пауза", "2"],
    ["Пауза после продолжения", "Портал", "Пауза", "N"],
    ["Ещё один шаг", "Программа", "Пауза", "N + 1"],
    ["Продолжение после возврата", "Портал", "Расчёт завершён", "3200"],
    ["Остановка второго запуска", "Портал", "Расчёт остановлен", "1"],
]
STEPS = ("00-ready", "01-paused", "02-stepped", "03-running", "04-paused", "05-manual",
         "06-hidden", "07-offline", "08-online", "09-returned", "10-completed", "11-paused", "12-cancelled")
ACTIONS = {"labStep": (1, 2), "labPause": (3, 4), "labResume": (9, 10), "labCancel": (11, 12)}


def exercise(text):
    require(text.count(HEADER) == 1, "Нужна таблица с указанием источника команды")
    lines = text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()[1:]
    require([[s.strip() for s in line.strip("|").split("|")] for line in lines] == TABLE,
            "Сверьте интерфейс, действие и число подтверждённых тактов")


def boundary(action, start, accepted, end):
    require(start <= accepted <= end, "Счётчик уменьшился")
    if action == "labPause":
        require(2 < start and end < 3199, "Пауза должна произойти во время расчёта")
    else:
        require(start == accepted, "Запуск продвинулся до подтверждения")
    if action == "labStep":
        require((start, end) == (1, 2), "Шаг должен продвинуть модель ровно на один такт")
    elif action == "labCancel":
        require(start == end == 1, "Остановка изменила запись на паузе")
    elif action == "labResume":
        require(end == 3200, "Расчёт не завершён")


def receipts(data):
    states, actions = data["states"], data["actions"]
    require(set(actions) == set(ACTIONS), "Нужны все четыре команды портала")
    ids = set()
    for op, (i, j) in ACTIONS.items():
        before, after = states[STEPS[i]], states[STEPS[j]]
        body, reply, proof = (actions[op][key] for key in ("request", "response", "receipt"))
        token = body["command"]
        require(valid_uuid(token) and token not in ids, "Команде нужен собственный идентификатор")
        ids.add(token)
        require(body == dict(action=op, command=token, **address(before), control=before["control"]),
                "Команда адресована другому состоянию")
        validate(body, reply)
        require(proof == dict(reply, replayed=True), "Квитанция относится к другой команде")
        require(address(before) == address(after) and after["control"] != before["control"]
                and after["actor"] == "portal" and after["command"] == token,
                "Запуск сменился или действие не подтверждено")
        require(reply["childPid"] == ("" if op == "labCancel" else before["childPid"]),
                "Дочерняя консоль изменилась")
        boundary(op, before["ticks"], reply["ticks"], after["ticks"])


def refusals(data):
    expected = ["instance_unavailable", "project_changed", "invalid_transition", "receipt_missing",
                "command_conflict", "command_conflict", "revision_conflict", "revision_conflict",
                "lab_unavailable", "lab_unavailable", "revision_conflict", "run_changed"]
    errors = data["refusals"]
    require([e["response"]["error"] for e in errors] == expected, "Неполная проверка отказов")
    states = data["states"]
    first = states[STEPS[1]]
    for i, item in enumerate(errors):
        address_part = {} if i == 0 else dict(version=1, id=first["id"], pid=first["pid"])
        require(item["response"] == dict(ok=False, error=expected[i], **address_part),
                "Отказ от другого экземпляра")
    step = data["actions"]["labStep"]["request"]
    reserved = {a["request"]["command"] for a in data["actions"].values()}
    stages = (1, 1, 1, 1, 1, 2, 1, 4, 6, 8, 5, 10)
    actions = ("labStep", "labStep", "labPause", "labReceipt", "labResume", "labReceipt",
               "labStep", "labResume", "labStep", "labResume", "labResume", "labStep")
    for pos, index in enumerate(stages):
        body, state = errors[pos]["request"], states[STEPS[index]]
        token = body["command"]
        if pos in (4, 5):
            require(token == step["command"], "Повтор должен содержать идентификатор шага")
        else:
            require(valid_uuid(token) and token not in reserved, "Нужна новая команда")
            reserved.add(token)
        expected_body = dict(action=actions[pos], **address(state), control=state["control"], command=token)
        if pos == 0:
            expected_body["pid"] = first["childPid"]
        if pos == 1:
            require(valid_uuid(body["project"]) and body["project"] != first["project"], "Нужен иной проект")
            expected_body["project"] = body["project"]
        if actions[pos] == "labReceipt":
            expected_body["operation"] = "labStep"
        require(body == expected_body, "Неверная команда в проверке отказов")


def verify_windows(row, visible, switched):
    active = "neuron-lab" if visible else "designer"
    modes = ["designer", "neuron-lab"] if switched else ["neuron-lab"]
    expected = [dict(scenario=m, visible=m == active, minimized=False) for m in modes]
    require(row["active"] == active and sorted(row["windows"], key=lambda w: w["scenario"]) == expected
            and row["project"] == dict(open=False, label="", channels=0), "Неверный режим или общий проект")


def check(folder):
    data = read(folder / "lab-control.json")
    qt = read(folder / "qt.json")
    return verify_export(folder, data, qt)


def verify_export(folder, data, qt):
    seen, states = data["observations"], data["states"]
    require(data["status"] == "passed" and len(data["checks"]) >= 27 and data["qt_checks"] >= 81,
            "Не все действия выполнены")
    require(set(qt) == set(STEPS) and set(seen) == set(STEPS) - {"03-running", "07-offline"}
            and set(states) == set(STEPS) - {"00-ready", "07-offline"}, "Проверьте журнал наблюдений")
    main, queue, parent = data["designer"], data["queue"], seen[STEPS[0]]
    verify_state(main, 1, False)
    first, second = [states[STEPS[i]] for i in (1, 11)]
    pids = {main["pid"], parent["pid"], queue["pid"], first["childPid"]}
    require(len(pids) == 4 and all(uint64(pid) for pid in pids) and main["id"] != parent["id"]
            and second["childPid"] not in (main["pid"], parent["pid"], queue["pid"]),
            "Проверьте независимость консоли, задания и двух графических приложений")
    tokens = {first["project"], main["project"], first["runId"], second["runId"]}
    require(len(tokens) == 4 and all(valid_uuid(t) for t in tokens), "Проверьте адреса проектов и запусков")
    require(qt[STEPS[6]] == qt[STEPS[7]] == qt[STEPS[8]] and states[STEPS[6]] == states[STEPS[8]]
            and seen[STEPS[6]] == seen[STEPS[8]], "Перезапуск диспетчера изменил скрытый расчёт")
    require(len({s["control"] for s in states.values()}) == len(states) - 1, "Повтор версии управления")
    require(qt[STEPS[1]]["directory"] and qt[STEPS[11]]["directory"] and
            qt[STEPS[1]]["directory"] != qt[STEPS[11]]["directory"], "Проверьте разделение записей")
    n = states[STEPS[4]]["ticks"]
    for i, name in enumerate(STEPS):
        native = qt[name]
        visible = i not in (6, 7, 8)
        phase = {3: "running", 10: "completed", 12: "cancelled"}.get(i, "paused")
        launch = first if i < 11 else second
        count = (0, 1, 2, native["ticks"], n, n+1, n+1, n+1, n+1, n+1, 3200, 1, 1)[i]
        pid = launch["childPid"] if i and i not in (10, 12) else ""
        run = dict(id=launch["runId"], pid=pid, hz=8000, ticks=count,
                   phase=phase, point=0, points=0) if i else None
        lab = dict(view="project", project=first["project"], label="Fig5", run=run)
        path = qt[STEPS[1 if i < 11 else 11]]["directory"] if i else ""
        require(native == dict(visible=visible, ticks=count, parent=parent["pid"], lab=lab,
                               directory=path, child=pid), "Ошибка в снимке Qt " + name)
        if name in seen:
            row = seen[name]
            require(row["lab"] == lab and row["pid"] == parent["pid"] and row["id"] == parent["id"]
                    and row["connection"] == "online" and row["switching"] is False,
                    "Изменился экземпляр в списке " + name)
            verify_windows(row, visible, i >= 6)
        if name in states:
            status = states[name]
            validate(dict(action="labStatus", **address(launch)), status)
            require(status["phase"] == phase and status["childPid"] == pid and
                    (2 < count <= status["ticks"] if i == 3 else status["ticks"] == count)
                    and status["id"] == parent["id"] and status["pid"] == parent["pid"]
                    and status["project"] == first["project"]
                    and status["actor"] == ("portal" if i in (2, 4, 10, 12) else "desktop"),
                    "Не совпали показания программы и браузера " + name)
    receipts(data)
    refusals(data)
    return recordings(folder / "completed", folder / "cancelled", data)


def negative_cases(folder):
    # Mutate in memory only. Recheck the original data after all refusals.
    data = read(folder / "lab-control.json")
    qt = read(folder / "qt.json")
    idx, = [i for i, w in enumerate(data["observations"]["06-hidden"]["windows"])
            if w["scenario"] == "neuron-lab"]
    mutations = {
        "GUI pause on wrong tick": ("qt", ("04-paused", "ticks"), 1),
        "browser step addressed to previous state": ("lab-control", ("actions", "labStep", "request", "control"), "00000000-0000-4000-8000-000000000001"),
        "replayed response presented as new acceptance": ("lab-control", ("actions", "labStep", "receipt", "replayed"), False),
        "receipt from another child": ("lab-control", ("actions", "labPause", "receipt", "childPid"), ""),
        "wrong actor": ("lab-control", ("states", "04-paused", "actor"), "desktop"),
        "hidden child declared visible": ("lab-control", ("observations", "06-hidden", "windows", idx, "visible"), True),
        "unexpected shared project": ("lab-control", ("observations", "06-hidden", "project", "open"), True),
        "different previous command": ("lab-control", ("refusals", 4,"request", "command"), "00000000-0000-4000-8000-000000000001"),
        "missing refusal": ("lab-control", ("refusals", 0,"response", "error"), "unavailable"),
        "incorrect action in a refusal": ("lab-control", ("refusals", 8,"request", "action"), "labResume"),
        "tick added by stop": ("lab-control", ("states", "12-cancelled", "ticks"), 2),
        "different queue trace": ("lab-control", ("queue", "sha256"), "0"*64),
        "wrong terminal phase": ("lab-control", ("observations", "10-completed", "lab", "run", "phase"), "cancelled")
    }
    rejected = []
    for label, (file, keys, value) in mutations.items():
        candidate, snapshots = deepcopy(data), deepcopy(qt)
        field = snapshots if file == "qt" else candidate
        for key in keys[:-1]:
            field = field[key]
        require(field[keys[-1]] != value, "Unchanged fixture for " + label)
        field[keys[-1]] = value
        try:
            verify_export(folder, candidate, snapshots)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("Accepted invalid export: " + label)
    verify_export(folder, data, qt)
    return rejected


class TestLabControlLesson(unittest.TestCase):
    def setUp(self):
        self.text = LESSON.read_text(encoding="utf-8-sig")

    def test_hidden_lab_has_no_shared_project(self):
        row = dict(active="designer", project=dict(open=False, label="", channels=0),
                   windows=[dict(scenario="neuron-lab", visible=False, minimized=False),
                            dict(scenario="designer", visible=True, minimized=False)])
        verify_windows(row, False, True)
        with self.assertRaises(ValueError):
            verify_windows(dict(row, project=dict(open=True, label="Fig5", channels=1)), False, True)
        row["windows"][0]["visible"] = True
        with self.assertRaises(ValueError):
            verify_windows(row, False, True)

    def test_examples(self):
        exercise(self.text)

    def test_reject_second_step_in_program(self):
        with self.assertRaises(ValueError):
            exercise(self.text.replace("Следующий шаг | Портал", "Следующий шаг | Программа"))

    def test_reject_hardcoded_pause(self):
        with self.assertRaises(ValueError):
            exercise(self.text.replace("Пауза | N |", "Пауза | 6 |"))

    def test_reject_double_step(self):
        with self.assertRaises(ValueError):
            boundary("labStep", 1, 1, 3)

    def test_accept_pending_block(self):
        boundary("labPause", 5, 6, 8)
        boundary("labPause", 5, 6, 6)
        with self.assertRaises(ValueError):
            boundary("labPause", 5, 6, 5)

    def test_reject_more_samples_after_stop_on_pause(self):
        with self.assertRaises(ValueError):
            boundary("labCancel", 1, 1, 2)

    def test_reject_missing_final_tick(self):
        with self.assertRaises(ValueError):
            boundary("labResume", 43, 43, 3199)

    def test_reject_receipt_as_clock(self):
        with self.assertRaises(ValueError):
            boundary("labStep", 1, 2, 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, nargs="+", required=True, help="Existing lab_control.py exports")
    parser.add_argument("--negative", action="store_true", help="Test corrupted in-memory copies of the first export")
    args = parser.parse_args()
    exercise(LESSON.read_text(encoding="utf-8-sig"))
    results = [check(p) for p in args.out]
    require(all(r == results[0] for r in results), "Расхождение между записями разных запусков")
    if args.negative:
        results[0]["rejected_alterations"] = negative_cases(args.out[0])
    print(json.dumps(dict(status="passed", exports=len(results), **results[0]), indent=2))
