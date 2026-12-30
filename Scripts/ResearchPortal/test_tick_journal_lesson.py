"""Verify the Fig5 tick exercise against the native journal and all 3200 generator samples."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

CHECKS = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal/TickJournalChecks.json"
# Input manifests include exact bytes. Both supported checkouts are
# derived below from the same five canonical files and fixed Git endings.
FIG5 = CHECKS.parents[2] / "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
NODES = {"local", "10.245.1.8", "10.245.1.15", "10.245.1.11", "10.245.1.12"}
TARGET = dict(object="PGenerator", parameter="Amplitude", unit="1")
RUN = dict(runId="6", ownerId="2", projectId="5", revision="1", machineId="3", instanceId="4",
           initiatedBy="window", execution="application", mode="interactive")
PLAN = [
    ("94", "window", "800", "0", 1, 0.25),
    ("91", "browser", "800", "1", 0.25, 0.75),
    ("92", "window", "801", "0", 0.75, 0.5),
    ("93", "browser", "802", "0", 0.5, 0.5),
]
OUTPUT = {"0": 0, "A": 0.75, "B": 0.5}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Повтор поля JSON")
    return obj


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def record_hash(record):
    raw = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode()).hexdigest()


def snapshot(ending):
    require(ending in {"LF", "CRLF"}, "Неизвестный формат строк снимка")
    files = []
    for name in ("Interface.xml", "Model_00.xml", "Parameters_00.xml", "README.md", "project.ini"):
        contents = (FIG5 / name).read_bytes().replace(b"\r\n", b"\n")
        if ending == "CRLF":
            contents = contents.replace(b"\n", b"\r\n")
        files.append(dict(path=name, bytes=len(contents), sha256=sha256(contents).hexdigest()))
    return record_hash(dict(version=1, files=files))


def simulate(record):
    """Apply changes before sample N. The generator holds its value until the pulse ends."""
    require(isinstance(record, dict) and set(record) ==
            {"format", "run", "initial", "channels", "changes", "changeCount"} and
            record["format"] == "NeuroModeler.Experiment/1" and record["run"] == RUN,
            "Нужна запись интерактивного запуска Fig5 в приложении")
    initial = record["initial"]
    require(isinstance(initial, dict) and set(initial) == {"experiment", "engineSha256", "snapshotSha256"}
            and initial["experiment"] == "neuron:variant:Fig5" and digest(initial["engineSha256"])
            and digest(initial["snapshotSha256"]), "Неверные начальные условия Fig5")
    hz, ticks = 8000, 3200
    require(record["channels"] == [dict(channelId="1", frequencyHz=hz, targetTicks=str(ticks), controls=[TARGET])],
            "Нужен один канал 8 кГц и только PGenerator.Amplitude в единицах 1")
    changes = record["changes"]
    require(isinstance(changes, list) and record["changeCount"] == str(len(changes)),
            "Неполный журнал воздействий")
    level, held, left, cursor = 1., 0., 0, 0
    edge = hz // 10  # 100 ms delay
    outputs = []
    for tick in range(ticks):
        order = 0
        while cursor < len(changes):
            e = changes[cursor]
            require(isinstance(e, dict), "Ожидается объект воздействия")
            if e.get("completedTicks") != str(tick):
                break
            require(set(e) == {"commandId", "actor", "runId", "channelId", "target", "completedTicks",
                               "order", "modelTimeSeconds", "previous", "accepted"} and
                    e["runId"] == RUN["runId"] and e["channelId"] == "1" and e["target"] == TARGET,
                    "Воздействие адресовано другому запуску, каналу или параметру")
            require(e["order"] == str(order) and e["modelTimeSeconds"] == tick / hz,
                    f"Неверный порядок или модельное время перед тактом {tick}")
            require(type(e["previous"]) in (int, float) and e["previous"] == level,
                    f"Разрыв последовательности значений перед тактом {tick}")
            level = e["accepted"]
            require(type(level) in (int, float) and 0 <= level <= 1, "Недопустимая амплитуда")
            cursor += 1
            order += 1
        if tick == edge:
            held, left = level, hz // 1000  # 1 ms rectangular pulse at 5 Hz
            edge += hz // 5
        outputs.append(held if left else 0.)
        if left:
            left -= 1
    require(cursor == len(changes), "Нарушена последовательность границ тактов")
    return outputs


def verify_record(record, samples):
    predicted = simulate(record)
    sequence = [(e["commandId"], e["actor"], e["completedTicks"], e["order"], e["previous"], e["accepted"])
                for e in record["changes"]]
    require(sequence == PLAN, "Нужны все четыре команды в порядке применения, включая повтор перед тактом 802")
    require(isinstance(samples, str) and len(samples) == len(predicted), "Нужны ровно 3200 отсчётов")
    for tick, (code, expected) in enumerate(zip(samples, predicted)):
        if OUTPUT.get(code) != expected:
            raise ValueError(f"PGenerator.Output на такте {tick}, ожидалось {expected}, получено {OUTPUT.get(code, code)}")


def parse_native(text):
    rows = {}
    prefixes = set()
    for line in text.splitlines():
        match = re.fullmatch(r"[ \t]*(?:([0-9]+):[ \t]+)?(Fig5JournalRecord|Fig5Samples)(?:[ \t](.*))?", line)
        if match:
            prefix, name, value = match.groups()
            require(name not in rows and value, f"Повтор или пустая строка {name}")
            rows[name] = value
            prefixes.add(prefix)
    require(len(rows) == 2 and len(prefixes) == 1, "Требуются журнал и отсчёты одного теста CTest")
    record = json.loads(rows["Fig5JournalRecord"], object_pairs_hook=unique)
    samples = rows["Fig5Samples"]
    verify_record(record, samples)
    return record, samples


def verify(data):
    require(isinstance(data, dict) and {"sample", "samples", "platforms"} <= data.keys(),
            "Нужны образец журнала, отсчёты и результаты по узлам")
    record, samples, rows = data["sample"], data["samples"], data["platforms"]
    verify_record(record, samples)
    fields = {"node", "snapshot_sha256", "ending", "engine_sha256", "record_sha256", "samples_sha256"}
    require(isinstance(rows, list) and len(rows) == len(NODES) and
            all(isinstance(r, dict) and fields <= r.keys() and isinstance(r["node"], str)
                and digest(r["engine_sha256"]) for r in rows) and {r["node"] for r in rows} == NODES,
            "Проверьте все пять узлов без повторений")
    require(record["initial"]["engineSha256"] in {r["engine_sha256"] for r in rows},
            "Образец не принадлежит ни одному из узлов")
    sample_hash = sha256(samples.encode("ascii")).hexdigest()
    for row in rows:
        copy = deepcopy(record)
        require(row["snapshot_sha256"] == snapshot(row["ending"]),
                f"Изменились входные данные на узле {row['node']}")
        copy["initial"]["engineSha256"] = row["engine_sha256"]
        copy["initial"]["snapshotSha256"] = row["snapshot_sha256"]
        if row["node"] == "local":
            require(copy == record, "Образец должен соответствовать локальному запуску")
        require(record_hash(copy) == row["record_sha256"],
                f"Не совпала контрольная сумма журнала на узле {row['node']}")
        require(sample_hash == row["samples_sha256"],
                f"Не совпала контрольная сумма отсчётов на узле {row['node']}")
    return {"platforms": len(rows), "commands": len(record["changes"]), "ticks": len(samples)}


def verify_log(data, text, node):
    result = verify(data)
    record, samples = parse_native(text)
    require(node in NODES, "Неизвестный узел")
    row = next(r for r in data["platforms"] if r["node"] == node)
    require(record_hash(record) == row["record_sha256"] and samples == data["samples"],
            "Вывод теста не соответствует выбранному узлу")
    return dict(result, node=node)


def load_checks():
    return json.loads(CHECKS.read_bytes(), object_pairs_hook=unique)


class TickJournalLesson(unittest.TestCase):
    def setUp(self):
        self.data = load_checks()
        self.record = self.data["sample"]
        self.samples = self.data["samples"]
        self.changes = self.record["changes"]

    def test_native_records(self):
        self.assertEqual(verify(self.data), dict(platforms=5, commands=4, ticks=3200))
        self.assertEqual(self.samples, "0"*800 + "A"*8 + "0"*1592 + "B"*8 + "0"*792)

    def test_invisible_missing_assignment(self):
        before = simulate(self.record)
        self.changes.pop()
        self.record["changeCount"] = "3"
        self.assertEqual(simulate(self.record), before)
        with self.assertRaisesRegex(ValueError, "802"):
            verify_record(self.record, self.samples)

    def test_broken_chain(self):
        for i in range(4):
            bad = deepcopy(self.record)
            bad["changes"][i]["previous"] = 0
            with self.subTest(i=i), self.assertRaisesRegex(ValueError, "Разрыв"):
                simulate(bad)

    def test_wrong_boundary_or_identity(self):
        for i, key, value in ((1, "order", "0"), (1, "order", 1), (2, "modelTimeSeconds", 0.1),
                              (0, "previous", True), (2, "commandId", "94"), (2, "runId", "5"),
                              (0, "channelId", "2"), (0, "actor", "browser"), (3, "accepted", 0.25),
                              (1, "target", dict(TARGET, unit="mV")), (1, "completedTicks", 800)):
            bad = deepcopy(self.record)
            bad["changes"][i][key] = value
            with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                verify_record(bad, self.samples)
        self.changes.sort(key=lambda e: int(e["commandId"]))
        with self.assertRaises(ValueError):
            verify_record(self.record, self.samples)

    def test_wrong_pulse_start_hold_or_width(self):
        for tick, code in ((799, "A"), (800, "0"), (801, "B"), (807, "0"), (808, "A"),
                           (2399, "B"), (2400, "A"), (2407, "0"), (2408, "B"), (3199, "?")):
            wrong = self.samples[:tick] + code + self.samples[tick + 1:]
            with self.subTest(tick=tick), self.assertRaisesRegex(ValueError, f"PGenerator.Output на такте {tick},"):
                verify_record(self.record, wrong)
        with self.assertRaises(ValueError):
            verify_record(self.record, self.samples[:-1])

    def test_platform_substitution(self):
        for field in ("engine_sha256", "snapshot_sha256", "ending", "record_sha256", "samples_sha256", "node"):
            bad = deepcopy(self.data)
            bad["platforms"][0][field] = bad["platforms"][1]["node"] if field == "node" else "0"*64
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(bad)

    def test_log_pair(self):
        first = "Fig5JournalRecord " + json.dumps(self.record)
        second = "Fig5Samples " + self.samples
        row = next(r for r in self.data["platforms"] if r["engine_sha256"] == self.record["initial"]["engineSha256"])
        for prefix in ("", "453: "):
            text = prefix + first + "\r\n" + prefix + second
            self.assertEqual(verify_log(self.data, text, row["node"])["node"], row["node"])
        for text in (first, second, first+"\n"+second+"\n"+first, "453: "+first+"\n"+second, "453: "+first+"\n454: "+second):
            with self.assertRaises(ValueError):
                parse_native(text)
        foreign = deepcopy(self.record)
        foreign["initial"]["engineSha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "выбранному узлу"):
            verify_log(self.data, "Fig5JournalRecord " + json.dumps(foreign) + "\n" + second, row["node"])


if __name__ == "__main__":
    if any(arg.partition("=")[0] in ("--log", "--node") for arg in sys.argv[1:]):
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--log", type=Path, required=True)
        parser.add_argument("--node", choices=sorted(NODES), required=True)
        args = parser.parse_args()
        print(json.dumps(verify_log(load_checks(), args.log.read_text(encoding="utf-8-sig"), args.node)))
    else:
        unittest.main()
