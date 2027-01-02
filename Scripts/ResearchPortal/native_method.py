"""Read-only developer check for the shared-queue exercise (no learner records)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from fig5_method import COUNT, HZ, COLUMNS, require

LESSON = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal/NativeQueue.md"
HEADER = "| Задание | Инициатор | Управление | Команда | Амплитуда | Итог | Тактов |"
ROUTES = [
    ("А", "window", "browser", "resume", 0.5, "completed", COUNT),
    ("Б", "browser", "window", "resume", 1, "completed", COUNT),
    ("В", "browser", "window", "cancel", 1, "cancelled", 0),
]


def lesson(text):
    require(text.count(HEADER) == 1, "Нужна таблица самопроверки очереди")
    labels = {"Проектировщик": "window", "Браузер": "browser", "Продолжить": "resume",
              "Отменить": "cancel", "Завершён": "completed", "Отменён": "cancelled"}
    rows = []
    for line in text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()[1:]:
        key, start, via, action, amp, state, ticks = [s.strip() for s in line.strip("|").split("|")]
        rows.append((key, labels.get(start), labels.get(via), labels.get(action),
                     float(amp.replace(",", ".")), labels.get(state), int(ticks)))
    require(rows == ROUTES, "Сверьте инициатора, команду, амплитуду, итог и число тактов")
    return rows


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def verified(path, expected):
    blob = path.read_bytes()
    require(digest(blob) == expected, "Изменён файл " + path.name)
    return blob


def check_run(folder, index, key, task):
    name, start, via, action, amplitude, outcome, ticks = task
    require(bool(re.fullmatch(r"[1-9][0-9]{0,19}", key)), "Некорректный номер расчёта")
    rows = [r for r in index["runs"] if r["id"] == key]
    require(len(rows) == 1, f"{name}. Номер расчёта не найден или неоднозначен")
    row = rows[0]
    require(row.get("initiatedBy", "browser") == start and row["state"] == outcome and
            row["ticks"] == ticks and row["targetTicks"] == COUNT, f"{name}. Неверный инициатор или итог")
    for field, expected, origin in (("submission", "submit", start), ("command", action, via)):
        token = row[field]
        event = index["commands"][token]
        body = event["request"]
        require(event["id"] == key and body["command"] == token and body["action"] == expected
                and event.get("initiatedBy", "browser") == origin, f"{name}. Проверьте источник команды {expected}")
        if expected == "submit":
            require(body["paused"] is True and body["experiment"] == row["experiment"],
                    f"{name}. Задание должно начинаться с паузы")
            submission = body
        else:
            require(body["id"] == key, f"{name}. Команда относится к другому расчёту")
    base = folder / "runs" / key
    request = json.loads(verified(base / "request.json", row["requestSha256"]))
    receipt = json.loads(verified(base / "receipt.json", row["receiptSha256"]))
    result = receipt.pop("result")
    run, initial = request["run"], request["initial"]
    require(receipt == request and run["runId"] == result["runId"] == key and
            run["ownerId"] == index["owner"] and run["machineId"] == index["machine"] and
            run["initiatedBy"] == start and run["execution"] == "background" and run["mode"] == "fixed" and
            initial["experiment"] == row["experiment"] and result["outcome"] == outcome and
            result["channels"] == [{"channelId": request["channels"][0]["channelId"], "completedTicks": str(ticks)}],
            f"{name}. Условия в квитанции отличаются от задания")
    inputs = json.loads(verified(base / "inputs.json", initial["snapshotSha256"]))
    if start == "window":
        source = initial["source"]
        require(source == inputs["source"] == row["source"] and source["amplitude"] == amplitude and
                all(source[k] == submission[k] for k in ("command","id","pid","project","revision","channel","amplitude"))
                and initial["experiment"] == "project:variant:Fig5" and "publication" not in initial,
                f"{name}. Не подтверждён снимок открытого проекта")
    else:
        require("source" not in initial and "source" not in inputs and "source" not in row and
                initial["experiment"] == "neuron:variant:Fig5" and initial["publication"] == "neuron:publication:2022",
                f"{name}. Требуется исходный Fig5")
    manifest = json.loads(verified(base / "output/manifest.json", result["artifactSha256"]))
    trace = verified(base / "output/trace.bin", manifest["traceSha256"])
    require(manifest["requestSha256"] == row["requestSha256"] and manifest["runId"] == key and
            manifest["columns"] == COLUMNS and manifest["frequencyHz"] == HZ and manifest["ticks"] == ticks and
            manifest["bytes"] == len(trace) == ticks * 72, f"{name}. Проверьте состав и длину записи")
    for i, sample in enumerate(struct.iter_unpack("<9d", trace)):
        signal = amplitude if 800 <= i < 808 or 2400 <= i < 2408 else 0
        require(sample[8] == signal, f"{name}. Другой входной сигнал на такте {i}")
    return {"task": name, "start": start, "control": via, "action": action, "outcome": outcome,
            "samples": ticks, "trace_sha256": digest(trace)}


def verify(folder, keys):
    tasks = lesson(LESSON.read_text(encoding="utf-8-sig"))
    require(len(keys) == len(set(keys)) == len(tasks), "Нужны три разных номера расчётов")
    index = json.loads((folder / "queue.json").read_bytes())
    return [check_run(folder, index, key, task) for key, task in zip(keys, tasks)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("ids", nargs=3)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.workspace, args.ids), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        parser.error(str(error))
