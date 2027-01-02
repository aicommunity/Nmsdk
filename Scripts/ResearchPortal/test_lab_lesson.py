"""Check the Fig5 exercise, independent Qt evidence and complete laboratory archives."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from designer_integration import valid_uuid, verify_state
from designer_steps import verify
from desktop_integration import DesktopTemp, uint64
from dispatch_integration import read, require, sha
from smoke import reference

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "Docs/ResearchPortal/LabSession.md"
HEADER = "| Состояние | Окно лаборатории | Такты лаборатории по данным портала | Такты задания в очереди |"
TABLE = [
    ["После шага", "Видно", "1", "Нет задания"],
    ["После смены сценария и запуска задания", "Скрыто", "1", "0"],
    ["Диспетчер недоступен", "Скрыто", "Нет подтверждения", "Нет подтверждения"],
    ["Связь восстановлена", "Скрыто", "1", "0"],
    ["После завершения задания и возврата", "Видно", "1", "3200"],
    ["Первый запуск завершён", "Видно", "3200", "3200"],
    ["Второй запуск остановлен", "Видно", "1", "3200"],
]
NAMES = ("00-ready", "01-paused", "02-hidden", "03-offline", "04-online",
         "05-returned", "06-completed", "07-paused", "08-cancelled")


def exercise(text):
    require(text.count(HEADER) == 1, "Нужна одна таблица состояний")
    lines = text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()[1:]
    require([[s.strip() for s in line.strip("|").split("|")] for line in lines] == TABLE,
            "Различайте паузу в лаборатории, паузу задания и отсутствие подтверждения")


def identities(main, lab, queue, first, second):
    require(all(uint64(row["id"]) and uint64(row["pid"]) for row in (main, lab, queue))
            and main["id"] != lab["id"], "Различайте два экземпляра и задание")
    live = {main["pid"], lab["pid"], first["pid"], queue["pid"]}
    require(len(live) == 4 and uint64(first["pid"]) and uint64(second["pid"])
            and second["pid"] not in (main["pid"], lab["pid"]), "Перепутаны процессы")
    # The OS can reuse a PID after a worker exits.
    tokens = {main["project"], lab["lab"]["project"], first["id"], second["id"]}
    require(len(tokens) == 4 and all(valid_uuid(t) for t in tokens), "Повтор адреса проекта или запуска")


def timeline(data, qt):
    seen = data["observations"]
    require(set(qt) == set(NAMES) and set(seen) == set(NAMES) - {"03-offline"},
            "Проверьте независимость наблюдений при потере связи")
    main, parent = data["designer"], seen["00-ready"]
    verify_state(main, 1, False)
    first, second = [qt[k]["lab"]["run"] for k in ("01-paused", "07-paused")]
    identities(main, parent, data["queue"], first, second)
    require(qt["02-hidden"] == qt["03-offline"] == qt["04-online"]
            and seen["02-hidden"] == seen["04-online"], "При перезапуске изменился скрытый расчёт")
    folders = [qt[n]["directory"] for n in ("01-paused", "07-paused")]
    require(all(folders) and folders[0] != folders[1], "Коллизия записей")
    for i, name in enumerate(NAMES):
        step = qt[name]
        visible = i not in (2, 3, 4)
        ticks = 0 if i == 0 else 3200 if i == 6 else 1
        launch = first if i < 7 else second
        phase = {6: "completed", 8: "cancelled"}.get(i, "paused")
        pid = launch["pid"] if i and phase == "paused" else ""
        run = dict(id=launch["id"], pid=pid, hz=8000, ticks=ticks,
                   point=0, points=0, phase=phase) if i else None
        lab = dict(project=parent["lab"]["project"], view="project", label="Fig5", run=run)
        require(step == dict(lab=lab, child=pid, parent=parent["pid"], ticks=ticks,
                             visible=visible, directory=folders[int(i >= 7)] if i else ""),
                f"Неверное состояние Qt на шаге {name}")
        if name in seen:
            row = seen[name]
            active = "neuron-lab" if visible else "designer"
            modes = ["neuron-lab"] if i < 2 else ["designer", "neuron-lab"]
            expected = [dict(scenario=m, visible=m == active, minimized=False) for m in modes]
            require(row["lab"] == lab and row["id"] == parent["id"] and row["pid"] == parent["pid"]
                    and row["connection"] == "online" and row["switching"] is False
                    and row["active"] == active and row["project"] == dict(open=False, label="", channels=0)
                    and sorted(row["windows"], key=lambda w: w["scenario"]) == expected,
                    f"Данные портала расходятся с Qt на шаге {name}")


def normalized(names, raw):
    require(len(names) == len(set(names)) == 30 and len(raw) % 240 == 0, "Нужны 30 разных имён")
    order = [names.index(n) for n in sorted(names)]
    return b"".join(struct.pack("<30d", *(row[j] for j in order))
                    for row in struct.iter_unpack("<30d", raw))


def validate_experiment(doc, count):
    expected = ("Complete", "Готово") if count == 3200 else ("Stopped", "Прервано")
    require(doc["format"] == "NeuronLab/1" and doc["name"] == "Fig5"
            and doc["duration"] == 400 and doc["hz"] == 8000 and doc["state"] in expected
            and valid_uuid(doc["runId"]), "Проверьте проект, частоту, длительность и способ остановки")
    # The article and the test driver set different comparison windows.
    require(0 <= doc["start"] < doc["end"] <= 0.4, "Неверные границы сравнения")


def common_columns(first, second):
    require(len(first) == len(second) == 30 and len(set(first)) == 30 and set(first) == set(second),
            "Наборы имён полной и прерванной записей различаются")


def recordings(full, stopped, data=None):
    rows, digest = reference(ROOT)
    archive = b"".join(struct.pack("<9d", *row) for row in rows)
    columns = read(ROOT / "Bin/Configs/NeuronLab/References/Fig5.json")["columns"]
    require(sha256(archive).hexdigest() == digest, "Подменён архив")
    traces, selected, runs, names = [], [], set(), []
    for path, part, size in ((full, "completed", 3200), (stopped, "cancelled", 1)):
        meta = read(path / "trace.json")
        raw = (path / "trace.bin").read_bytes()
        doc = read(path / "experiment.json")
        ref = read(path / "reference.json")
        validate_experiment(doc, size)
        require(ref["kind"] == "archive" and ref["columns"] == columns and ref["rows"] == 3200
                and ref["hz"] == meta["hz"] == 8000 and (path / "reference.bin").read_bytes() == archive,
                "Изменены контрольная запись или частота")
        runs.add(doc["runId"])
        names.append(sorted(meta["columns"]))
        require(len(raw) == size * 240 and set(columns) <= set(names[-1]), "Проверьте длину записи и имена")
        traces.append(normalized(meta["columns"], raw))
        indices = [names[-1].index(c) for c in columns]
        sample = b"".join(struct.pack("<9d", *(row[j] for j in indices))
                          for row in struct.iter_unpack("<30d", traces[-1]))
        selected.append(sample)
        if data is not None:
            details = dict(ticks=size, width=30, sha256=sha256(raw).hexdigest(),
                           selected_sha256=sha256(sample).hexdigest(), experiment_sha256=sha(path / "experiment.json"))
            require(details == data[part] and data["columns"] == columns, "Расхождение с протоколом " + part)
    common_columns(*names)
    require(len(runs) == 2 and traces[0][:240] == traces[1]
            and selected[0][:72] == selected[1], "Остановленный запуск должен сохранить первый такт")
    measured = verify(selected[0], archive, 1)
    samples = list(struct.iter_unpack("<9d", selected[0]))
    peaks = [max(range(839, 1600), key=lambda i: samples[i][c]) for c in (2, 5)]
    require(peaks == [913, 924], "Проверьте индексы максимумов")
    if data is not None:
        queue = data["queue"]
        require(measured == data["comparison"] and queue["sha256"] == measured["sha256"]
                and measured["max_abs_errors"] == queue["max_abs_errors"]
                and queue["engine_sha256"] == data["console_sha256"] and queue["ticks"] == 3200
                and peaks == queue["peak_ticks"], "Не подтверждено совпадение с заданием")
    return dict(columns=names[0], normalized_sha256=sha256(traces[0]).hexdigest(),
                selected_sha256=measured["sha256"], first_sha256=sha256(traces[1]).hexdigest(),
                peaks=peaks, max_abs_errors=measured["max_abs_errors"])


def check(folder):
    data = read(folder / "lab-session.json")
    qt = read(folder / "qt.json")
    require(data["status"] == "passed" and data["qt_checks"] >= 54 and len(data["checks"]) >= 19,
            "Неполный протокол")
    timeline(data, qt)
    return recordings(folder / "completed", folder / "cancelled", data)


class TestLabLesson(unittest.TestCase):
    def setUp(self):
        self.text = LESSON.read_text(encoding="utf-8-sig")

    def test_windows_cleanup_retries_only_temporary_locks(self):
        temp = DesktopTemp(prefix="nm-cleanup-")
        self.addCleanup(temp.cleanup)
        locked = PermissionError("test lock")
        locked.winerror = 5
        with patch("desktop_integration.time.sleep") as delay:
            with patch("tempfile.TemporaryDirectory.cleanup", side_effect=[locked, None]) as clean:
                temp.cleanup()
                self.assertEqual(clean.call_count, 2)
            delay.assert_called_once_with(0.05)
            with patch("tempfile.TemporaryDirectory.cleanup", side_effect=locked) as clean:
                with self.assertRaises(PermissionError):
                    temp.cleanup()
                self.assertEqual(clean.call_count, 7)
            with patch("tempfile.TemporaryDirectory.cleanup", side_effect=OSError("test I/O")) as clean:
                with self.assertRaises(OSError):
                    temp.cleanup()
                self.assertEqual(clean.call_count, 1)

    def test_article_window_and_localized_archive(self):
        items = read(ROOT / "Bin/Configs/NeuronLab/catalog.json")["articles"]
        article, = (a for a in items if a["id"] == "72")
        self.assertIn("Fig5", article["models"])
        self.assertEqual(article["window"], [105, 200])
        self.assertIn(article["title"], self.text)
        self.assertIn("start = 0.105", self.text)
        self.assertIn("end = 0.2", self.text)
        doc = dict(format="NeuronLab/1", name="Fig5", hz=8000, duration=400,
                   start=0.105, end=0.2, state="Прервано", runId="00000000-0000-4000-8000-000000000001")
        validate_experiment(doc, 1)
        validate_experiment(dict(doc, state="Готово"), 3200)
        with self.assertRaises(ValueError):
            validate_experiment(doc, 3200)
        with self.assertRaises(ValueError):
            validate_experiment(dict(doc, duration=200), 1)

    def test_table(self):
        exercise(self.text)

    def test_reject_stale_counts(self):
        with self.assertRaises(ValueError):
            exercise(self.text.replace("Нет подтверждения | Нет подтверждения", "1 | 0"))

    def test_reject_swapped_counts(self):
        with self.assertRaises(ValueError):
            exercise(self.text.replace("Скрыто | 1 | 0", "Скрыто | 0 | 1"))

    def test_reject_target_duration(self):
        with self.assertRaises(ValueError):
            exercise(self.text.replace("остановлен | Видно | 1 |", "остановлен | Видно | 3200 |"))

    def test_reject_renamed_extra_column(self):
        names = [str(i) for i in range(29)] + ["PGenerator.OutputPotential"]
        common_columns(names, names[::-1])
        with self.assertRaises(ValueError):
            common_columns(names, names[:-1] + ["PGenerator.OutputPotential_"])

    def test_match_by_name(self):
        names = [str(i) for i in range(30)]
        raw = struct.pack("<30d", *range(30))
        reversed_row = struct.pack("<30d", *reversed(range(30)))
        self.assertEqual(normalized(names, raw), normalized(names[::-1], reversed_row))
        self.assertNotEqual(normalized(names, raw), normalized(names, reversed_row))
        with self.assertRaises(ValueError):
            normalized(names[1:] + names[-1:], raw)

    def test_separate_launch_and_pid(self):
        ids = [f"00000000-0000-4000-8000-{i:012d}" for i in range(1, 5)]
        main = dict(id="1", pid="11", project=ids[0])
        lab = dict(id="2", pid="12", lab=dict(project=ids[1]))
        queue = dict(id="3", pid="13")
        first, second = [dict(id=i, pid="14") for i in ids[2:]]
        identities(main, lab, queue, first, second)
        with self.assertRaises(ValueError):
            identities(main, lab, queue, first, dict(first, pid="15"))
        with self.assertRaises(ValueError):
            identities(main, lab, dict(queue, pid="14"), first, second)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, nargs="+", help="Existing lab_session.py exports")
    mode.add_argument("--records", type=Path, nargs=2, metavar=("FULL", "STOPPED"),
                      help="Two native Fig5 directories. Checks recordings only, without GUI or queue evidence.")
    args = parser.parse_args()
    exercise(LESSON.read_text(encoding="utf-8-sig"))
    if args.records:
        result = recordings(*args.records)
        print(json.dumps(dict(status="passed", scope="recordings_only", ticks=[3200, 1],
                              milliseconds=[400, 0.125], **result), indent=2))
        raise SystemExit(0)
    results = [check(p) for p in args.out]
    require(all(r == results[0] for r in results), "Расхождение между записями после сопоставления по именам")
    print(json.dumps(dict(status="passed", exports=len(results), **results[0]), indent=2))
