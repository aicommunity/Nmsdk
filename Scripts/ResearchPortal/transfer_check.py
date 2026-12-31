"""Check a private transfer worksheet and/or an automated Fig5 bundle. Never assigns credit."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "Docs/ResearchPortal/Transfer"
CLOCK = 8000
N = 3200
ROW = struct.Struct("<9d")
COLUMNS = ["t0", "t1", *(f"{m}.Output[{i}]" for m in ("CSNM", "IaF") for i in range(3)), "PGenerator.Output"]
CONTROL = {"object": "PGenerator", "parameter": "Amplitude", "unit": "1"}
SHEETS = {"F": (800, .25), "G": (2400, .375)}
PENDING = dict.fromkeys(
    "code consent experience baseline unseen sheet setup prediction refutation firstActionSeconds "
    "elapsedSeconds quote review".split()
)
PENDING.update(schema="nm-transfer/1", status="pending", observations=[], measurements=[])


def need(ok, what):
    if not ok:
        raise ValueError(what)


def fields(obj, names, name):
    need(type(obj) is dict and obj.keys() == set(names.split()), name)


def number(x):
    return type(x) in (float, int) and -1e20 < x < 1e20


def integer(x, start=0, stop=10**9):
    return type(x) is int and start <= x <= stop


def text(x):
    return type(x) is str and 0 < len(x.strip()) <= 4000


def digest(x):
    return type(x) is str and bool(re.fullmatch("[a-f0-9]{64}", x))


def run_id(x):
    return type(x) is str and bool(re.fullmatch("[1-9][0-9]{0,19}", x)) and int(x) < 2**64


def load(path):
    def unique(pairs):
        obj = dict(pairs)
        need(len(pairs) == len(obj), "duplicate JSON key")
        return obj

    def finite(token):
        raise ValueError("nonfinite JSON value")

    return json.loads(path.read_bytes(), object_pairs_hook=unique, parse_constant=finite)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected():
    # The signal is formed at the edge, including the last command before that tick.
    # Spike positions below are measured observations specific to these variants.
    rows = {}
    for case in ("fixed", "Fa", "Fb", "Ga", "Gb"):
        commands, heights = [], [1, 1]
        if case != "fixed":
            edge, low = SHEETS[case[0]]
            commands = [[edge - 3, low], [edge + int(case[1] == "b"), 1]]
            if case[1] == "b":
                heights[0 if edge == 800 else 1] = low
        rows[case] = dict(commands=commands, heights=heights,
                          CSNM=[i for i, h in zip((817, 2417), heights) if h == 1],
                          IaF=[i for i, h in zip((820, 2420), heights) if h == 1],
                          matchesArchive=heights == [1, 1])
    return rows


def check_materials(source):
    ref = load(DOC / "Reference.json")
    fields(ref, "schema kind humanObservation frequencyHz ticks amplitudeUnit timeUnit toleranceMs archiveSha256 rows", "reference")
    need(ref["schema"] == "nm-transfer-reference/1" and ref["kind"] == "automated-reference"
         and ref["humanObservation"] is False and ref["frequencyHz"] == CLOCK and ref["ticks"] == N
         and (ref["timeUnit"], ref["amplitudeUnit"], ref["toleranceMs"]) == ("ms", "1", .0005),
         "reference units")
    need(json.dumps(ref["rows"], sort_keys=True) == json.dumps(expected(), sort_keys=True), "reference cases")
    need(load(DOC / "Record.json") == PENDING, "the distributed form must be blank")
    guide = "\n".join(p.read_text(encoding="utf-8") for p in DOC.glob("*.ru.md"))
    topics = load(source / "App/ResearchPortal/web/course.json")["topics"]
    lesson = next((t for t in topics if t["id"] == "09"), None)
    need(lesson is not None, "course topic 09")
    steps = " ".join(lesson["steps"])
    need("2400" in steps and "2401" in steps and "797" not in steps and "2397" not in steps,
         "check the assignment against the current course before recruiting")
    for item in re.findall(r"\]\(([^)]+)\)", guide):
        rel, _, anchor = item.partition("#")
        path = (DOC / rel).resolve()
        if not path.is_file():
            path = source / path.relative_to(ROOT)
        need(path.is_file(), f"missing guide link {rel}")
        if anchor:
            need(f'name="{anchor}"' in path.read_text(encoding="utf-8"), f"anchor {anchor}")
    for sheet, (edge, low) in SHEETS.items():
        page = (DOC / f"Participant-{sheet}.ru.md").read_text(encoding="utf-8")
        for i, suffix in enumerate("ab"):
            line = f"| {sheet}{suffix} | Интерактивный | {str(low).replace('.', ',')} перед тактом {edge - 3} | Перед тактом {edge + i} |"
            need(line in page, "assignment " + sheet + suffix)
        need(not any(k in page for k in ("Observer.ru.md", "Reference.json", "817", "820", "2417", "2420")),
             "answer in worksheet")
    ui = (source / "App/ResearchPortal/web/index.html").read_text(encoding="utf-8")
    for label in ("Интерактивный режим", "Запустить исходный Fig5", "Добавить команду", "Разряды за 400 мс"):
        need(label in ui, "outdated UI label " + label)
    help_text = (source / "Bin/Help/ru/portal-runs.html").read_text(encoding="utf-8")
    for label in ("Фоновые расчёты…", "Запланировать", "Повторить расчёт…", "Запустить повтор"):
        need(label in help_text, "outdated help " + label)
    path = source / "Bin/Configs/NeuronLab/References/Fig5.dat"
    need(sha(path) == ref["archiveSha256"], "Fig5 publication reference changed")
    payload = path.read_bytes()
    need(int.from_bytes(payload[:4], "big") == N * ROW.size, "archive size")
    raw = zlib.decompress(payload[4:])
    need(len(raw) == N * ROW.size, "archive encoding")
    return list(ROW.iter_unpack(raw))


def check_measurements(rows, sheet):
    """Distinguish a wrong or missing measurement from malformed private data."""
    edge, _ = SHEETS[sheet]
    index = 0 if sheet == "F" else 1
    roles = ["fixed", sheet + "a", sheet + "b", sheet + "b-repeat"]
    seen = {}
    errors = []
    need(type(rows) is list and len(rows) <= 4, "measurement count")
    for m in rows:
        fields(m, "role id receipt origin commands timesMs signal otherTick otherHeight CSNM IaF "
                  "matchesArchive replayOf originalReceipt comparison", "measurement fields")
        role = m["role"]
        need(role in roles and role not in seen and run_id(m["id"]) and digest(m["receipt"]), "role, number or receipt")
        need(all(p["id"] != m["id"] and p["receipt"] != m["receipt"] for p in seen.values()), "duplicate run")
        seen[role] = m
        repeat = role.endswith("-repeat")
        plan = expected()[role.split("-")[0]]
        need(m["origin"] in ("window", "browser") and type(m["matchesArchive"]) is bool, "origin or archive")
        need(type(m["commands"]) is list and len(m["commands"]) <= 128 and
             all(type(c) is list and len(c) == 2 and integer(c[0], 0, N - 1) and number(c[1]) and 0 <= c[1] <= 1
                 for c in m["commands"]), "commands")
        need(type(m["timesMs"]) is list and len(m["timesMs"]) == len(m["commands"]) and
             all(number(t) for t in m["timesMs"]), "model times")
        need(type(m["signal"]) is list and len(m["signal"]) == 5 and all(number(v) for v in m["signal"])
             and integer(m["otherTick"], 0, N - 1) and number(m["otherHeight"]), "input samples")
        for model in ("CSNM", "IaF"):
            need(type(m[model]) is list and all(integer(t, 0, N - 1) for t in m[model]), "markers")
        if repeat:
            need(run_id(m["replayOf"]) and digest(m["originalReceipt"]) and
                 m["comparison"] in ("match", "different", "unavailable"), "replay")
        else:
            need(all(m[f] is None for f in ("replayOf", "originalReceipt", "comparison")), "primary comparison")
        for key in ("commands", "CSNM", "IaF", "matchesArchive"):
            if m[key] != plan[key]:
                errors.append(role + "." + key)
        if any(abs(t - c[0] / 8) > .0005 + 1e-12 for t, c in zip(m["timesMs"], m["commands"])):
            errors.append(role + ".timesMs")
        if m["signal"] != [0, *([plan["heights"][index]] * 3), 0]:
            errors.append(role + ".signal")
        if m["otherTick"] != 3200 - edge or m["otherHeight"] != 1:
            errors.append(role + ".other")
        if m["origin"] != ("window" if repeat else "browser"):
            errors.append(role + ".origin")
    errors.extend(role + ".missing" for role in roles if role not in seen)
    original, replay = (seen.get(k) for k in roles[-2:])
    if replay and (not original or replay["replayOf"] != original["id"] or replay["comparison"] != "match"
                   or replay["originalReceipt"] != original["receipt"]):
        errors.append(roles[-1] + ".binding")
    return errors


def check_record(rec):
    """A session is a human report. A valid form is never proof of a human observer."""
    need(type(rec) is dict and rec.keys() == PENDING.keys() and rec["schema"] == PENDING["schema"], "form schema")
    if rec["status"] == "pending":
        need(rec == PENDING, "pending form contains participant data")
        return {"form": "pending", "observations": 0}
    need(rec["status"] == "recorded" and rec["consent"] is True and text(rec["code"]) and
         re.fullmatch("P[0-9]{2,6}", rec["code"]), "consent and local code")
    need(rec["experience"] in ("new", "experienced") and rec["baseline"] in ("observed", "reported", "unknown")
         and type(rec["unseen"]) is bool and rec["sheet"] in ("F", "G"), "preconditions")
    env = rec["setup"]
    fields(env, "Nmsdk Rdk PulseLib Bin build os browser language screens isolated", "environment")
    need(all(text(env[k]) for k in env if k not in ("screens", "isolated")) and type(env["isolated"]) is bool,
         "environment fields")
    need(type(env["screens"]) is list and env["screens"], "screens")
    for screen in env["screens"]:
        fields(screen, "width height scalePercent", "screen")
        need(all(integer(n, 1, 100000) for n in screen.values()), "screen dimensions")
    for key in ("prediction", "refutation", "quote"):
        need(rec[key] is None or text(rec[key]), key)
    first, total = rec["firstActionSeconds"], rec["elapsedSeconds"]
    need(integer(total) and (first is None or integer(first, 0, total)), "elapsed seconds")
    hints = False
    commands = []
    last = 0
    need(type(rec["observations"]) is list, "observation list")
    for item in rec["observations"]:
        fields(item, "second kind note", "observation")
        need(integer(item["second"], last, total) and text(item["note"]) and item["kind"] in
             ("difficulty", "return", "correction", "request", "manual", "hint", "shown", "technical",
              "browser", "window", "other"), "observation timeline")
        hints |= item["kind"] in ("hint", "shown")
        if item["kind"] in ("browser", "window"):
            commands.append(item["kind"])
            need(first is not None and first <= item["second"], "command before first action")
        last = item["second"]
    review = rec["review"]
    fields(review, "actions explanation transfer reason", "human assessment")
    need(review["actions"] in ("independent", "assisted", "unfinished") and
         review["explanation"] in ("supported", "incomplete", "unknown") and
         review["transfer"] in ("observed", "not-demonstrated", "undetermined") and text(review["reason"]),
         "observer assessment")
    need(not hints or review["actions"] != "independent", "record delivered assistance")
    if review["actions"] != "unfinished":
        need(first is not None, "missing first action")
    if review["explanation"] == "supported":
        need(text(rec["quote"]), "missing explanation")
    differences = check_measurements(rec["measurements"], rec["sheet"])
    if review["transfer"] == "observed":
        need(rec["unseen"] and rec["baseline"] == "observed" and env["isolated"] and
             review["actions"] == "independent" and review["explanation"] == "supported" and
             text(rec["prediction"]) and text(rec["refutation"]) and
             "browser" in commands and "window" in commands[commands.index("browser") + 1:] and not differences,
             "independent observation lacks supporting conditions")
    return {"form": "recorded", "measurementDifferences": differences}
