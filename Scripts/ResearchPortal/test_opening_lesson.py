"""Verify the exercise and the two GUI openings, save receipt and independent Fig5 trace."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import struct
import unittest
from xml.etree import ElementTree

from application_run import advance
from background_designer import VARIANT, source_id
from designer_integration import valid_uuid, verify_state
from designer_steps import verify as verify_full
from desktop_integration import fig5, uint64
from dispatch_integration import require, sha, read
from fig5_method import sources
from save_designer import FILES

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "Docs/ResearchPortal/Opening.md"
HEADER = "| Окно | Как открыто | Амплитуда после сохранения Б | Связь после закрытия В | Тактов в задании |"
TABLE = [
    ["А", "Штатная программа", "1", "Подтверждена", "0"],
    ["Б", "Первая команда", "0,5", "Подтверждена", "3200"],
    ["В", "Вторая команда", "1", "Не подтверждена", "0"],
]


def exercise(text):
    require(text.count(HEADER) == 1, "Нужна таблица трёх окон")
    body = text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()[1:]
    rows = [[s.strip() for s in line.strip("|").split("|")] for line in body]
    require(rows == TABLE, "Сверьте порядок открытия, сохранение Б, закрытие В и запуск в Б")
    return rows


def independent(before, opened):
    require(set(before) == {"existing", "first", "second"} and len(opened) == 2, "Нужны три окна")
    for item in before.values():
        verify_state(item, 1, False)
        require(uint64(item["id"]) and uint64(item["pid"]), "Некорректный адрес")
    for k in ("id", "pid", "project", "revision"):
        require(len({item[k] for item in before.values()}) == 3, "Окна должны различаться по " + k)
    require(len({s["channels"][0]["channel"] for s in before.values()}) == 3, "Общий идентификатор канала")
    require(opened[0]["command"] != opened[1]["command"], "Повтор команды не создаёт второе окно")
    for opening, key in zip(opened, ("first", "second"), strict=True):
        state = before[key]
        require(valid_uuid(opening["command"]) and opening == dict(ok=True, phase="ready",
                command=opening["command"], id=state["id"], pid=state["pid"]), "Подтверждено другое окно")


def closed(events, opened):
    absent = dict(ok=True, command=opened[1]["command"], phase="unconfirmed")
    require(events == dict(status=absent, replay=absent, survivor=opened[0]),
            "После закрытия В прежняя команда не должна выбирать Б или новое окно")


def files_match(files):
    inputs = fig5(ROOT / "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5")
    before = files["before"]
    require(set(before) == {"source", "existing", "first", "second"}
            and all(row == before["source"] and set(row) == set(inputs) for row in before.values()),
            "Начните с одинаковых исходных документов")
    for name, data in inputs.items():
        lf = data.replace(b"\r\n", b"\n")
        require(before["source"][name] in {sha256(s).hexdigest() for s in (lf, lf.replace(b"\n", b"\r\n"))},
                "Изменён исходный файл " + name)
    after = files["after"]
    require(after == dict(before, first=after["first"]), "Изменён другой проект")
    saved = after["first"]
    require(set(saved) == {name for _, name in FILES} and
            all(re.fullmatch(r"[a-f0-9]{64}", s) for s in saved.values()), "Ожидаются семь документов")
    return sha256("".join(f"{role}:{saved[name]}\n" for role, name in FILES).encode("ascii")).hexdigest()


def amplitude(path):
    nodes = ElementTree.parse(path).findall(".//PGenerator/Parameters/Amplitude")
    require(len(nodes) == 1 and float(nodes[0].text) == 0.5, "Нужна амплитуда 0,5 в обоих файлах")


def verify_save(folder, e):
    edited, clean = e["edited"], e["after"]["first"]
    verify_state(edited, 0.5, True, e["before"]["first"])
    verify_state(clean, 0.5, False, edited)
    require(e["after"] == dict(e["before"], first=clean)
            and clean["revision"] != e["before"]["first"]["revision"], "Ошибка редакции или адреса сохранения")
    receipt = e["save"]
    fields = {k: edited[k] for k in ("id", "pid", "project", "revision", "channels")}
    require(valid_uuid(receipt["command"]) and
            receipt == dict(fields, ok=True, version=1, operation="save", destination="original",
                            files=7, command=receipt["command"], replayed=False, sha256=files_match(e["files"])),
            "Квитанция относится к другому составу или редакции проекта")
    saved = folder / "saved"
    names = {path.name for path in saved.iterdir()}
    hashes = e["files"]["after"]["first"]
    require(names in (set(hashes), set(hashes) - {"settings.qt"}) and
            all(sha(saved / name) == hashes[name] for name in names), "Изменены сохранённые документы")
    for name in ("Model_00.xml", "Parameters_00.xml"):
        amplitude(saved / name)
    return clean, len(names)


def verify_run(folder, report, clean):
    action = report["evidence"]["experiment"]
    start, final = action["start"], action["final"]
    advance(start, final, "browser", "completed")
    key = start["runId"]
    require(uint64(key) and start["phase"] == "paused" and start["ticks"] == 0
            and final["ticks"] == 3200 and start["initiatedBy"] == start["actor"] == "browser"
            and start["error"] == final["error"] == start["artifactSha256"] == ""
            and all(valid_uuid(r[k]) for r in (start, final) for k in ("control", "command")),
            "Проверьте начальную паузу и границу полного расчёта")
    home = folder / "calculation"
    xml = [home / "snapshot" / name for name in ("Model_00.xml", "Parameters_00.xml")]
    for path in xml:
        amplitude(path)
    address = {k: clean[k] for k in ("id", "pid", "project", "revision")}
    origin = dict(address, command=start["command"], dirty=False, amplitude=0.5, channel=clean["channels"][0]["channel"],
                  modelSha256=sha256(b"\0".join(p.read_bytes() for p in xml)).hexdigest())
    inputs = read(home / "inputs.json")
    require(start["source"] == inputs["source"] == origin and inputs["reset"] is True
            and inputs["files"] == [dict(path=p.name, bytes=p.stat().st_size, sha256=sha(p)) for p in xml]
            and inputs["frequencyHz"] == 8000 and inputs["targetTicks"] == 3200
            and inputs["generator"] == dict(amplitude=0.5, frequencyHz=5, delaySeconds=0.1, pulseSeconds=0.001),
            "Нужен снимок сохранённой редакции Б")
    request = read(home / "request.json")
    receipt = read(home / "receipt.json")
    result = receipt.pop("result")
    channel = source_id(origin["channel"])
    require(request == receipt and request["initial"] == dict(experiment=VARIANT, source=origin,
                engineSha256=report["gui_sha256"], snapshotSha256=sha(home / "inputs.json"))
            and request["run"]["instanceId"] == clean["id"] and request["run"]["runId"] == key
            and request["run"]["projectId"] == source_id(clean["project"])
            and request["run"]["revision"] == source_id(clean["revision"])
            and request["run"]["execution"] == "application" and request["run"]["initiatedBy"] == "browser"
            and request["run"]["mode"] == "fixed" and request["changes"] == []
            and request["channels"] == [dict(channelId=channel, frequencyHz=8000, targetTicks="3200", controls=[])],
            "Проверьте источник запроса и его связь с квитанцией")
    manifest = home / "output/manifest.json"
    meta = read(manifest)
    trace = (home / "output/trace.bin").read_bytes()
    require(result == dict(runId=key, outcome="completed", artifactSha256=sha(manifest),
                           channels=[dict(channelId=channel, completedTicks="3200")])
            and final["artifactSha256"] == sha(manifest) and meta["runId"] == key and meta["instanceId"] == clean["id"]
            and meta["channelId"] == channel and meta["ticks"] == 3200 and meta["bytes"] == len(trace)
            and meta["requestSha256"] == sha(home / "request.json")
            and meta["traceSha256"] == sha256(trace).hexdigest(), "Неверное происхождение записи")
    archive = b"".join(struct.pack("<9d", *row) for row in sources(ROOT))
    comparison = verify_full(trace, archive, 0.5)
    require(action["result"] == dict(comparison, runId=key, initiatedBy="browser", actor="browser",
                receipt_sha256=sha(home / "receipt.json"), artifact_sha256=sha(manifest)),
            "Результат не подтверждён независимой проверкой")
    return comparison["sha256"]


def verify(folder):
    exercise(LESSON.read_text(encoding="utf-8-sig"))
    report = read(folder / "open-designer.json")
    require(report["status"] == "passed", "Сценарий не завершён")
    e = report["evidence"]
    independent(e["before"], report["opened"])
    closed(e["closed"], report["opened"])
    clean, count = verify_save(folder, e)
    return dict(instance=clean["id"], process=clean["pid"], savedFiles=count,
                runId=e["experiment"]["final"]["runId"], traceSha256=verify_run(folder, report, clean))


class OpeningLesson(unittest.TestCase):
    def test_table(self):
        text = LESSON.read_text(encoding="utf-8-sig")
        self.assertEqual(exercise(text), TABLE)
        for src, dst in (("0,5", "1"), ("Не подтверждена", "Подтверждена"), ("3200", "3199")):
            with self.assertRaises(ValueError):
                exercise(text.replace(src, dst))

    def test_disconnected_copy_must_not_select_another(self):
        first, second = dict(command="a", phase="ready"), dict(command="b", phase="ready")
        status = dict(ok=True, command="b", phase="unconfirmed")
        valid = dict(status=status, replay=status, survivor=first)
        closed(valid, [first, second])
        for item in (dict(valid, replay=second), dict(valid, survivor=second), dict(valid, status=first)):
            with self.assertRaises(ValueError):
                closed(item, [first, second])

    def test_source_and_sibling_must_not_change(self):
        initial = {k: sha256(v).hexdigest() for k, v in
                   fig5(ROOT / "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5").items()}
        before = dict.fromkeys(("source", "existing", "first", "second"), initial)
        after = dict(before, first={n: "a"*64 for _, n in FILES})
        for name in ("source", "existing", "second"):
            with self.assertRaisesRegex(ValueError, "другой проект"):
                files_match(dict(before=before, after=dict(after, **{name: after["first"]})))

    def test_all_three_addresses_must_be_distinct(self):
        seq = itertools.count(1)
        def uid():
            return f"00000000-0000-4000-8000-{next(seq):012d}"
        before = {name: dict(id=str(i), pid=str(10+i), label="Fig5", ok=True, version=1, dirty=False,
                  project=uid(), revision=uid(), channels=[dict(channel=uid(), index=0, amplitude=1)])
                  for i, name in enumerate(("existing", "first", "second"), 1)}
        opened = [dict(ok=True, phase="ready", command=uid(), id=s["id"], pid=s["pid"])
                  for s in (before["first"], before["second"])]
        independent(before, opened)
        for k in ("id", "pid", "project", "revision"):
            bad = dict(before, second=dict(before["second"], **{k: before["first"][k]}))
            with self.assertRaises(ValueError):
                independent(bad, opened)
        with self.assertRaises(ValueError):
            independent(before, opened[::-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--out", type=Path)
    args, extra = parser.parse_known_args()
    if args.out:
        print(json.dumps(verify(args.out), ensure_ascii=False))
    unittest.main(argv=[__file__, *extra])
