"""Check the worked example and, with --out, read a completed application_run.py export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
from xml.etree import ElementTree

from background_designer import VARIANT, source_id
from designer_integration import valid_uuid
from designer_steps import verify as verify_full
from desktop_integration import uint64
from fig5_method import COUNT, HZ, COLUMNS, require, sources

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "Docs/ResearchPortal/ApplicationRun.md"
HEADER = "| Серия | Экземпляр | Запуск | Пауза в ходе расчёта | Последняя команда | Амплитуда | Итог | Тактов |"
ROUTES = [
    ("А", "1", "Проектировщик", "Портал", "Проектировщик", "0,5", "Завершён", "3200"),
    ("Б", "2", "Портал", "—", "—", "1", "Завершён", "3200"),
    ("В", "1", "Портал", "Проектировщик", "Портал", "1", "Остановлен", "808–3199"),
    ("Г", "1", "Портал", "—", "Проектировщик", "1", "Остановлен", "0"),
]


def lesson(text):
    require(text.count(HEADER) == 1, "Нужна таблица самопроверки для расчёта в Проектировщике")
    lines = text.split(HEADER)[1].strip().split("\n\n", 1)[0].splitlines()[1:]
    rows = [tuple(cell.strip() for cell in line.strip("|").split("|")) for line in lines]
    require(len(rows) == len(ROUTES), "Нужны четыре серии")
    for row, expected in zip(rows, ROUTES):
        require(row[:5] == expected[:5], expected[0] + ". Сверьте экземпляр, инициатора и управление")
        require(row[5:] == expected[5:], expected[0] + ". Сверьте амплитуду, итог и число тактов")
    return rows


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def timeline(frames, phases, actors):
    first = frames[0]
    require(uint64(first["runId"]) and first["ticks"] == 0 and first["initiatedBy"] == actors[0]
            and first["source"]["command"] == first["command"], "Начните с паузы на нулевом такте")
    require(len({r["control"] for r in frames}) == len(frames), "Повторена редакция управления")
    previous = None
    for run, phase, actor in zip(frames, phases, actors, strict=True):
        require(run["runId"] == first["runId"] and run["source"] == first["source"]
                and run["initiatedBy"] == first["initiatedBy"], "Нельзя объединять разные запуски")
        require(run["phase"] == phase and run["actor"] == actor and not run["error"]
                and valid_uuid(run["control"]) and valid_uuid(run["command"]),
                "Сверьте состояние и источник команды")
        require(type(run["ticks"]) is int and 0 <= run["ticks"] <= COUNT, "Некорректное число тактов")
        if phase in ("running", "paused"):
            require(run["ticks"] < COUNT and run["artifactSha256"] == "",
                    "Промежуточный снимок не подтверждает окончание")
        if previous:
            require(previous["ticks"] <= run["ticks"] and
                    (previous["command"] == run["command"]) == (phase == "completed"),
                    "Нарушена последовательность команд или тактов")
        previous = run
    return frames[-1]


def record(folder, key, actor, amplitude, outcome, final=None):
    require(uint64(key), "Некорректный номер расчёта")
    home = folder / key
    request = read(home / "request.json")
    receipt = read(home / "receipt.json")
    result = receipt.pop("result")
    require(receipt == request, "Условия в квитанции отличаются от запроса")
    origin = request["initial"]["source"]
    require(uint64(origin["id"]) and uint64(origin["pid"]) and
            all(valid_uuid(origin[k]) for k in ("project", "channel", "command", "revision")),
            "Неверный адрес открытого проекта")
    channel = source_id(origin["channel"])
    identity = read(folder / "identity.json")
    require(request["run"] == dict(runId=key, instanceId=origin["id"], ownerId=identity["owner"],
                                   machineId=identity["machine"], projectId=source_id(origin["project"]),
                                   revision=source_id(origin["revision"]), execution="application",
                                   mode="fixed", initiatedBy=actor)
            and request["channels"] == [dict(channelId=channel, controls=[], frequencyHz=HZ, targetTicks=str(COUNT))]
            and request["changes"] == [] and request["changeCount"] == "0",
            "Нужен фиксированный расчёт в заданном экземпляре Проектировщика")
    inputs = read(home / "inputs.json")
    require(request["initial"]["snapshotSha256"] == digest(home / "inputs.json")
            and request["initial"]["experiment"] == inputs["experiment"] == VARIANT
            and inputs["reset"] is True and inputs["startTimeSeconds"] == inputs["channelIndex"] == 0
            and inputs["frequencyHz"] == HZ and inputs["targetTicks"] == COUNT
            and inputs["source"] == origin and type(origin["amplitude"]) in (int, float)
            and inputs["generator"]["amplitude"] == origin["amplitude"] == amplitude
            and origin["dirty"] is (amplitude == 0.5), "Не совпали снимок, сброс или применённая амплитуда")
    xml = [home / "snapshot" / name for name in ("Model_00.xml", "Parameters_00.xml")]
    require(inputs["files"] == [dict(path=p.name, bytes=p.stat().st_size, sha256=digest(p)) for p in xml]
            and origin["modelSha256"] == sha256(b"\0".join(p.read_bytes() for p in xml)).hexdigest(),
            "Изменён снимок модели")
    for path in xml:
        field, = ElementTree.parse(path).findall(".//PGenerator/Parameters/Amplitude")
        require(float(field.text) == amplitude, "В снимке другая амплитуда")
    manifest = home / "output/manifest.json"
    trace = home / "output/trace.bin"
    meta = read(manifest)
    count = meta["ticks"]
    require(type(count) is int and result == dict(runId=key, outcome=outcome, artifactSha256=digest(manifest),
                                                 channels=[dict(channelId=channel, completedTicks=str(count))]),
            "Проверьте итог и число тактов в квитанции")
    require(meta == dict(version=1, runId=key, instanceId=origin["id"], channelId=channel,
                                   requestSha256=digest(home / "request.json"), encoding="binary64-le",
                                   columns=COLUMNS, timeUnit="s", potentialUnit="1", frequencyHz=HZ,
                                   ticks=count, bytes=count*72, traceSha256=digest(trace))
            and trace.stat().st_size == count*72, "Изменена запись или её адрес")
    if final:
        require(final["source"] == origin and final["ticks"] == count and
                final["artifactSha256"] == result["artifactSha256"], "Окно и квитанция относятся к разным данным")
    return origin, trace.read_bytes()


def prefixes(full, partial, stop, empty):
    require(808 <= stop < COUNT and len(partial) == stop*72 and partial == full[:stop*72],
            "В. Нужна точная начальная часть Б до остановки, включая первый импульс")
    require(empty == b"", "Г. Отсутствие измерения нельзя заменять нулевым отсчётом")


def verify(folder):
    """The Qt frames show the controller. A receipt alone identifies only the initiator."""
    def frame(name):
        return read(folder / f"qt-{name}.json")

    log = (folder / "live.txt").read_text(encoding="utf-8").splitlines()
    require(log[-1:] == ["OK PASS"] and all(line.startswith("OK ") for line in log) and
            {"OK exit declined from hidden Designer", "OK declined cancellation kept the exact paused run",
             "OK confirmed exit from hidden Designer cancelled the paused run"} <= set(log),
            "Нужны подтверждения отказа от остановки и выхода из скрытого окна")
    require(frame("01")["run"] == {} and frame("02") == dict(run={}, errorCode="revision_conflict"),
            "Отказ и устаревшее подтверждение не должны запускать расчёт")
    runs = [frame(name)["run"] for name in ("03", "04", "05", "06", "07", "08", "09", "10", "exit")]
    a = timeline(runs[:4], ("paused", "paused", "running", "completed"),
                 ("window", "browser", "window", "window"))
    c = timeline(runs[4:7], ("paused", "paused", "cancelled"), ("browser", "window", "browser"))
    d = timeline(runs[7:], ("paused", "cancelled"), ("browser", "window"))
    require(0 < runs[1]["ticks"] <= runs[2]["ticks"] < COUNT and a["ticks"] == COUNT,
            "А. Проверьте паузу после начала и завершение")
    require(runs[5]["ticks"] == c["ticks"] and d["ticks"] == 0, "Остановка изменила границу записи")
    first, second = folder / "desktop-01", folder / "desktop-02"
    (b,) = [p.name for p in second.iterdir() if p.is_dir()]
    ids = [a["runId"], b, c["runId"], d["runId"]]
    require(len(set(ids)) == 4 and {p.name for p in first.iterdir() if p.is_dir()} == set(ids) - {b},
            "Требуются четыре разных запуска, повторный показ не учитывается")
    sa, edited = record(first, ids[0], "window", 0.5, "completed", a)
    sb, full = record(second, b, "browser", 1., "completed")
    sc, partial = record(first, ids[2], "browser", 1., "cancelled", c)
    sd, empty = record(first, ids[3], "browser", 1., "cancelled", d)
    require(all(sa[k] == sc[k] == sd[k] != sb[k] for k in ("id", "pid", "project", "channel"))
            and all(len({s[k] for s in (sa, sb, sc, sd)}) == 4 for k in ("revision", "command")),
            "Проверьте адреса двух экземпляров и четырёх редакций")
    archive = b"".join(struct.pack("<9d", *row) for row in sources(ROOT))
    verify_full(edited, archive, 0.5)
    verify_full(full, archive, 1.)
    prefixes(full, partial, c["ticks"], empty)
    report = {}
    for name, key, origin, pause, final, trace in zip(
            "АБВГ", ids, (sa, sb, sc, sd), (runs[1], None, runs[5], None),
            (a, None, c, d), (edited, full, partial, empty), strict=True):
        ticks = len(trace) // 72
        report[name] = dict(runId=key, amplitude=origin["amplitude"], ticks=ticks,
                            durationMs=ticks*1000/HZ, lastTick=ticks-1 if ticks else None,
                            initiatedBy=final["initiatedBy"] if final else "browser",
                            pausedBy=pause["actor"] if pause else None,
                            lastActor=final["actor"] if final else None,
                            outcome=final["phase"] if final else "completed",
                            traceSha256=sha256(trace).hexdigest())
    return report


class ApplicationLesson(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = LESSON.read_text(encoding="utf-8-sig")

    def test_example(self):
        self.assertEqual(lesson(self.text), ROUTES)

    def test_initiator_and_controller_are_distinct(self):
        for changed in ("| А | 1 | Портал | Проектировщик |", "| А | 2 | Проектировщик | Портал |"):
            with self.assertRaisesRegex(ValueError, "инициатора"):
                lesson(self.text.replace("| А | 1 | Проектировщик | Портал |", changed))

    def test_three_different_observation_lengths(self):
        for wrong in ("0", "3200", "807–3199"):
            with self.assertRaisesRegex(ValueError, "число тактов"):
                lesson(self.text.replace("808–3199", wrong))

    def test_stop_preserves_all_columns_and_no_extra_sample(self):
        full = b"".join(struct.pack("<9d", 0, 0, i, 0, 0, 0, 0, 0, 0) for i in range(COUNT))
        exact = full[:808*72]
        prefixes(full, exact, 808, b"")
        for changed in (exact[:-72], full[:809*72], full[72:809*72]):
            with self.assertRaisesRegex(ValueError, "точная"):
                prefixes(full, changed, 808, b"")
        with self.assertRaisesRegex(ValueError, "нулевым"):
            prefixes(full, exact, 808, bytes(72))

    def test_wrong_run_or_premature_receipt(self):
        first = dict(runId="1", source={"command": "11111111-1111-1111-1111-111111111111"}, ticks=0,
                     initiatedBy="window", actor="window", phase="paused", error="",
                     control="22222222-2222-2222-2222-222222222222", artifactSha256="")
        first["command"] = first["source"]["command"]
        pause = dict(first, actor="browser", ticks=1, command="44444444-4444-4444-4444-444444444444",
                     control="33333333-3333-3333-3333-333333333333")
        for bad, reason in ((dict(pause, runId="2"), "разные запуски"),
                            (dict(pause, artifactSha256="a"*64), "Промежуточный"),
                            (dict(pause, actor="window"), "источник команды")):
            with self.assertRaisesRegex(ValueError, reason):
                timeline([first, bad], ["paused", "paused"], ["window", "browser"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--out", type=Path)
    args, extra = parser.parse_known_args()
    suite = unittest.main(argv=[__file__, *extra], exit=False)
    if not suite.result.wasSuccessful():
        raise SystemExit(1)
    if args.out:
        print(json.dumps(verify(args.out), ensure_ascii=False, indent=2))
