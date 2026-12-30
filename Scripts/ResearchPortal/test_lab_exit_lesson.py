"""Verify the exercise and the two independent records exported by lab_exit.py."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from designer_integration import valid_uuid, verify_state
from desktop_integration import uint64
from dispatch_integration import read, require, sha
from lab_session import trace
from smoke import reference
from test_lab_control_lesson import verify_windows
from test_lab_lesson import normalized, validate_experiment

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "Docs/ResearchPortal/LabExit.md"
HEADER = "| Наблюдение | Консоль лаборатории | Подтверждено тактов | Архив готов |"
TABLE = [
    ["Отказ от выхода", "На паузе", "1", "Нет"],
    ["Ошибка сохранения после остановки", "Завершена", "1", "Нет"],
    ["Успешное сохранение", "Завершена", "1", "Да"],
    ["Повторное открытие", "Не запущена", "1", "Да"],
]


def exercise(text):
    require(text.count(HEADER) == 1, "Нужна таблица результатов")
    lines = text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()[1:]
    require([[s.strip() for s in line.strip("|").split("|")] for line in lines] == TABLE,
            "Различайте остановку, сохранение и чтение архива")
    for value in ("8 000 Гц", "0,125 мс", "240 байт", "3 200 тактов", "48 тактов"):
        require(value in text, "Сверьте единицы и расчёт длительности " + value)


def timeline(case, qt, retry):
    states = ["00-ready", "01-paused", "02-hidden", "03-question", "03-declined"]
    if retry:
        states += ["04-blocked", "04-conflict"]
    seen = case["observations"]
    require(set(qt) == set(states + ["05-exit"]) and set(seen) == set(states)
            and case["blocked"] is retry and case["registration_removed"] is True
            and case["parent_exit"] == 0 and case["worker_exited"] is True, "Неполный протокол выхода")
    designer, queue = case["designer"], case["queue"]
    verify_state(designer, 1, False)
    first, parent = qt["01-paused"], seen["00-ready"]
    run, project = first["lab"]["run"], parent["lab"]["project"]
    ids = {run["id"], project, designer["project"], case["reopened"]["snapshot"]["lab"]["project"]}
    processes = {designer["pid"], parent["pid"], first["child"], queue["pid"]}
    require(len(ids) == len(processes) == 4 and all(valid_uuid(t) for t in ids) and
            all(uint64(p) for p in processes) and uint64(parent["id"]) and parent["id"] != designer["id"]
            and first["directory"], "Проверьте адреса и процессы")
    for name in states + ["05-exit"]:
        visible = name in ("00-ready", "01-paused")
        ticks = int(name != "00-ready")
        phase = "cancelled" if name == "05-exit" else "failed" if name.startswith("04-") else "paused"
        child = first["child"] if ticks and phase == "paused" else ""
        job = dict(hz=8000, id=run["id"], phase=phase, pid=child, point=0, points=0, ticks=1) if ticks else None
        lab = dict(label="Fig5", project=project, run=job, view="project")
        require(qt[name] == dict(parent=parent["pid"], child=child, directory=first["directory"] if ticks else "",
                                 visible=visible, ticks=ticks, lab=lab), "Неверное состояние Qt " + name)
        if name in seen:
            row = seen[name]
            verify_windows(row, visible, not visible)
            require(row["pid"] == parent["pid"] and row["id"] == parent["id"] and row["lab"] == lab
                    and row["connection"] == "online" and row["switching"] is (name == "03-question"),
                    "Расхождение с порталом " + name)


def check(folder, data=None):
    if data is None:
        data = read(folder / "lab-exit.json")
    require(data["status"] == "passed" and set(data["cases"]) == {"normal", "retry"}, "Нужны оба сценария")
    rows, digest = reference(ROOT)
    archive = b"".join(struct.pack("<9d", *row) for row in rows)
    columns = read(ROOT / "Bin/Configs/NeuronLab/References/Fig5.json")["columns"]
    result, records = [], set()
    for key in ("normal", "retry"):
        case = data["cases"][key]
        path = folder / key
        retry = key == "retry"
        timeline(case, read(path / "qt.json"), retry)
        log = (path / "qt.log").read_text(encoding="utf-8").splitlines()
        require(case["qt_checks"] == len(log)-1 and log[-1] == "DONE exit"
                and log.count("OK stop question defaults to No") == 2
                and log.count("OK storage warning") == (2 if retry else 0)
                and log.count("OK changed trace blocks archive retry") == int(retry)
                and all(s.startswith("OK ") for s in log[:-1]), "Проверьте предупреждения и ответы")
        native = path / "cancelled"
        doc = read(native / "experiment.json")
        validate_experiment(doc, 1)
        records.add(doc["runId"])
        first = (path / "first.bin").read_bytes()
        selected, info = trace(native, 1, archive, columns)
        require(len(first) == 240 and first == (native / "trace.bin").read_bytes() and
                info == case["cancelled"] and info["sha256"] == case["first_sha256"]
                and selected == archive[:72], "Не совпали данные первого такта")
        header, ref = read(native / "trace.json"), read(native / "reference.json")
        require(ref["columns"] == columns and ref["rows"] == 3200 and ref["hz"] == 8000,
                "Неверная эталонная запись")
        view = case["reopened"]
        snap = view["snapshot"]
        require(view["run"] == doc["runId"] and view["reference"] == doc["referenceId"] == ref["traceId"]
                and view["trace_sha256"] == sha(native / "trace.bin") and view["reference_sha256"] == digest
                and view["files"] == sum(f.is_file() for f in native.rglob("*")) == 16
                and snap["ticks"] == 1 and not snap["child"] and snap["lab"]["run"] is None
                and snap["lab"]["view"] == "project" and snap["visible"] is True,
                "После чтения нужна сохранённая запись без работающей консоли")
        queue = case["queue"]
        require(queue["engine_sha256"] == data["console_sha256"] and queue["ticks"] == 3200
                and queue["peak_ticks"] == [913, 924], "Не подтверждено независимое задание")
        result.append(dict(first=sha256(normalized(header["columns"], first)).hexdigest(),
                           queue=queue["sha256"], reference=digest))
    require(len(records) == 2 and result[0] == result[1], "Проверьте независимость и совпадение данных")
    points = data["series"]["points"]
    require([(p["delay"], p["ticks"]) for p in points] == [(0.002, 48), (0.003, 48)]
            and len({p["run"] for p in points}) == 2 and all(valid_uuid(p["run"]) for p in points)
            and len({p["trace_sha256"] for p in points}) == 2, "Проверьте продолжение серии")
    series = []
    for index, point in enumerate(points, start=1):
        path = folder / "series" / f"{index:02d}"
        doc = read(path / "experiment.json")
        raw = (path / "trace.bin").read_bytes()
        meta = read(path / "trace.json")
        require(doc["runId"] == point["run"] and doc["state"] == "Complete" and doc["duration"] == 6
                and float(doc["changes"]["PGenerator.Delay"]) == point["delay"]
                and doc["hz"] == meta["hz"] == 8000 and len(raw) == point["ticks"] * 240
                and sha256(raw).hexdigest() == point["trace_sha256"], "Неверная запись точки серии")
        names = meta["columns"]
        require(set(names) == set(header["columns"]), "Различаются имена записанных величин")
        for tick, row in enumerate(struct.iter_unpack("<30d", raw)):
            require(abs(row[names.index("t0")] - tick / 8000) <= 1e-15 and
                    abs(row[names.index("t1")] - (tick + 1) / 8000) <= 1e-15, "Неверная граница такта")
        series.append(sha256(normalized(names, raw)).hexdigest())
    return dict(result[0], columns=sorted(header["columns"]), series=series)


def negative(folder):
    data = read(folder / "lab-exit.json")
    changes = [
        (("cases", "normal", "observations", "03-question", "switching"), False),
        (("cases", "normal", "observations", "03-declined", "lab", "run", "ticks"), 2),
        (("cases", "retry", "observations", "04-blocked", "lab", "run", "phase"), "cancelled"),
        (("cases", "retry", "observations", "04-conflict", "lab", "run", "pid"), "1"),
        (("cases", "retry", "first_sha256"), "0" * 64),
        (("cases", "retry", "registration_removed"), False),
        (("cases", "normal", "reopened", "snapshot", "ticks"), 3200),
        (("cases", "normal", "reopened", "snapshot", "child"), "1"),
        (("cases", "retry", "reopened", "reference_sha256"), "0" * 64),
        (("cases", "normal", "queue", "ticks"), 1),
        (("series", "points", 1, "delay"), 0.002),
        (("series", "points", 0, "trace_sha256"), "0" * 64),
    ]
    for keys, value in changes:
        candidate = deepcopy(data)
        target = candidate
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        try:
            check(folder, candidate)
        except ValueError:
            continue
        raise ValueError(f"Принята неверная запись {keys}")
    return len(changes)


class TestLabExitLesson(unittest.TestCase):
    def test_decisions(self):
        exercise(LESSON.read_text(encoding="utf-8-sig"))

    def test_incomplete_archive(self):
        with self.assertRaises(ValueError):
            exercise(LESSON.read_text(encoding="utf-8-sig").replace("Завершена | 1 | Нет", "Завершена | 1 | Да"))

    def test_reference_confused_with_recording(self):
        with self.assertRaises(ValueError):
            exercise(LESSON.read_text(encoding="utf-8-sig").replace("Не запущена | 1", "Не запущена | 3200"))

    def test_wrong_units(self):
        with self.assertRaises(ValueError):
            exercise(LESSON.read_text(encoding="utf-8-sig").replace("0,125 мс", "0,125 с"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, nargs="+", required=True, help="Exports from lab_exit.py")
    parser.add_argument("--negative", action="store_true", help="Reject altered in-memory reports")
    args = parser.parse_args()
    exercise(LESSON.read_text(encoding="utf-8-sig"))
    values = [check(path) for path in args.out]
    require(all(v == values[0] for v in values), "Расхождение результатов разных запусков")
    rejected = negative(args.out[0]) if args.negative else 0
    print(json.dumps(dict(status="passed", exports=len(values), rejected=rejected, **values[0]), indent=2))
