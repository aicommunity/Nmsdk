"""Prepare separate offline review materials and check coverage. Never grant acceptance."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import zipfile

import portal_assets as assets
import test_science_sources as sources
from transfer_check import ROOT, DOC as TRANSFER, check_materials, check_record, load, need, text

DOC = ROOT / "Docs/ResearchPortal"
SCHEMA = "nm-independent-review/1"
SHEETS = ("F", "G")
OBSERVER_GUIDE = "observer/Docs/ResearchPortal/Transfer"
PILOTS = {
    "Fig5": ("pulse", "event", "peak", "claim"),
    "Iris2022": ("minimum", "errors", "changes", "sample"),
}
DEVELOPER = {
    "devEnd": "Для первого импульса отличить последний активный такт от первого такта паузы.",
    "devLevel": "Предсказать уровень при известной фазе второго импульса.",
    "devCount": "Сопоставить число активных тактов и число импульсов.",
    "devWidth": "Пересчитать длительность в миллисекундах при удвоенной частоте.",
    "devMismatch": "Проверить правую границу и первый такт расхождения в примере с r ≤ W.",
    "devBoundary": "Проверить допустимость ширины независимо от загрузки проекта.",
    "devInstalledSteps": "Сверить расположение файлов, платформу и редакцию. Сменить версию комплекта до копирования команд. Проверить, что пути и условия согласованы.",
    "devSignalNote": "Открыть корректный и повреждённый ряд, переключить прогноз при том же файле. Для исходного ряда и половинного уровня первое расхождение на такте 2.",
    "devPairNote": "Сопоставить Control01 и Half01. Проверить 9 изменённых тактов, границы и разницу с повтором исходного ряда. По двум записям нельзя отличить правку кода от изменения Amplitude.",
    "devValidation": "Сопоставить сохранение и оба повтора. Проверить отсутствие класса и диагностику неверной ширины. Код 1 или 2 сам по себе не подтверждает её причину.",
}
FIELDS = {
    "science": ("source", "observation", "limits"),
    "methods": ("input", "response", "reason"),
    "course": ("action", "assistance", "explanation"),
}
OUTCOMES = {
    "science": ("supported", "revise", "unavailable"),
    "methods": ("supported", "revise", "unavailable"),
    "course": ("independent", "assisted", "unfinished", "unavailable"),
}


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def unique(rows, key):
    index = {x[key]: x for x in rows}
    need(len(index) == len(rows), "duplicate " + key)
    return index


def case(index, name, material):
    need(name not in index, "duplicate case " + name)
    index[name] = material


def publications(web):
    science, methods = {}, {}
    book = assets.decode(web["/ScienceCatalog.json"])
    proof = load(DOC / "ScienceSources.json")
    sources.local_check(ROOT, proof, book)
    works = unique(proof["works"], "ref")
    decisions = assets.decode(web["/ScienceDecisions.json"])["items"]
    for work in book["works"]:
        ref = work["ref"]
        origin = works[ref]
        case(science, f"source-{ref:02d}", {
            "publication": {k: v for k, v in work.items() if k != "experiments"},
            "edition": origin, "reports": sources.REPORTS[ref],
        })
        for row in work["experiments"]:
            key = row["id"]
            need(origin["assignments"][key] == [row["page"], *row["markers"]], key)
            case(science, key, {
                "source": f"source-{ref:02d}", "experiment": row,
                "measurements": {name: book["evidence"][name] for name in row["evidence"]},
            })
            case(methods, key, {"experiment": row, "exercise": decisions[key]})
    need(len(decisions) == 49 and methods.keys() == decisions.keys(), "science exercises")
    controls = load(DOC / "IrisPairs.json")
    science["30.05"]["recognition"] = controls
    science["30.05"]["recognitionLinux"] = load(DOC / "IrisPairsLinux.json")
    science["30.05"]["archive"] = assets.decode((ROOT / "App/ResearchPortal/data/Iris2022.json").read_bytes())
    methods["30.05"]["comparison"] = {
        "route": "#research/30.05", "object": 61, "stages": ["05", "06"],
        "input": 5, "unit": "ms", "otherClass": 134,
        "grid": {"periodTicks": 1334, "startTick": 0, "source": "transfer.py::fronts",
                 "05": [601, 601], "06": [601, 602], "measured": False},
    }
    for section in (science, methods):
        case(section, "topic-110", {"route": "#research/topic-110",
                                    "question": "Где измерен максимум в кабельной модели?"})
    pilots = load(DOC / "PilotData.json")["files"]
    for name, key, docs in (
            ("Fig5", "28.01", ["Fig5Method.md", "Fig5Pilot.md"]),
            ("Iris2022", "30.01", ["IrisSources.md", "IrisPilot.md"])):
        need(any(v.endswith(":" + name) for v in science[key]["experiment"]["variants"]), name)
        case(science, name, {"exercise": key, "reports": docs,
                             "sha256": {k: v for k, v in pilots.items() if k.startswith(name + ".")}})
    return science, methods


def course(web, methods):
    topics = assets.decode(web["/course.json"])["topics"]
    samples = unique(load(Path(__file__).with_name("CourseAnswers.json")), "task")
    practice = load(DOC / "PracticeEvidence.json")
    skills = set()
    observed = {}
    for topic in topics:
        tid = topic["id"]
        case(observed, tid, {"title": topic["title"], "goal": topic["goal"]})
        case(methods, "topic-" + tid, {k: v for k, v in topic.items() if k not in ("tasks", "evidence")})
        for item in topic["evidence"]:
            key = tid + ":" + item["skill"]
            skills.add(key)
            case(methods, key, {"criterion": item, "action": practice["actions"].get(key)})
        for task in topic["tasks"]:
            key = task["id"]
            sample = samples.pop(key)
            fields = unique(task["fields"], "id")
            need(fields.keys() == sample["accepted"].keys() and sample["field"] in fields, key)
            case(methods, key, {"exercise": task, "testInput": sample})
    need(len(topics) == 9 and not samples and len(skills) == 21 and
         skills == set(practice["actions"]) | set(practice["independent"]), "course coverage")
    for pilot, tasks in PILOTS.items():
        for key in tasks:
            need(('value="' + key + '"').encode() in web["/index.html"], key)
            case(methods, pilot + "-" + key,
                 {"selector": "signalTask" if pilot == "Fig5" else "irisTask", "value": key})
    for key, prompt in DEVELOPER.items():
        case(methods, "10-" + key, {"topic": "10", "element": key, "review": prompt})
    case(observed, "10", {"title": "Разработка собственного компонента на C++",
                          "goal": "Обосновать различие двух рядов, проверить условия, пояснить пределы вывода."})
    return observed


def materials():
    check_materials(ROOT)  # includes the blank original and the two worksheets
    web, _, _ = assets.sources(ROOT)
    science, methods = publications(web)
    observed = course(web, methods)
    data = {"science": science, "methods": methods, "course": observed}
    files = {f"{role}/Materials.json": encode(entries) for role, entries in data.items()}
    files["Instructions.md"] = (DOC / "IndependentReview.md").read_bytes()
    # Keep the relative links in the protocol, form notes and answer key.
    # This subtree is for the observer only. Never copy it into a handout.
    guidance = [TRANSFER / name for name in (
        "Session.ru.md", "Protocol.ru.md", "Record.ru.md", "Observer.ru.md",
        "Record.json", "Reference.json", *(f"Participant-{sheet}.ru.md" for sheet in SHEETS))]
    guidance.extend((ROOT / "Docs/GUI/Research/Observation.ru.md",
                     ROOT / "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/README.md",
                     ROOT / "Bin/Help/ru/portal-runs.html", ROOT / "Bin/Help/styles/help.css",
                     DOC / "ScheduleDelivery.md", DOC / "QueueReplay.md", DOC / "Fig5Pilot.md"))
    originals = {}
    for source in guidance + [DOC / name for name in (
            "Fig5Method.md", "IrisSources.md", "IrisPilot.md", "IrisPairs.md", "IrisPairs.json", "IrisPairsLinux.json")]:
        key = source.relative_to(ROOT).as_posix()
        raw = assets.lf(source.read_bytes())
        originals[key] = assets.sha(raw)
        if source in guidance:
            files["observer/" + key] = raw
    for sheet in SHEETS:
        name = f"Participant-{sheet}.ru.md"
        files[f"handouts/{sheet}/{name}"] = files[f"{OBSERVER_GUIDE}/{name}"]
    files = {path: assets.lf(content) for path, content in files.items()}
    manifest = {"schema": SCHEMA, "assets": assets.REVIEW, "originals": originals,
                "sha256": {path: assets.sha(raw) for path, raw in sorted(files.items())}}
    files["Manifest.json"] = encode(manifest)
    return files, data, assets.sha(files["Manifest.json"])


def template(role, entries, revision, sheet=None):
    form = {"schema": SCHEMA, "revision": revision, "role": role, "reviewer": None, "build": None}
    if role == "course":
        form.update(sheet=sheet, participant=None, consent=None)
    form["items"] = {key: dict.fromkeys(("result", *FIELDS[role])) for key in entries}
    return form


def editable(files, data, revision):
    forms = {f"{role}/Review.json": encode(template(role, data[role], revision))
             for role in ("science", "methods")}
    for sheet in SHEETS:
        forms[f"observer/{sheet}/Course.json"] = encode(template("course", data["course"], revision, sheet))
        forms[f"observer/{sheet}/Record.json"] = files[f"{OBSERVER_GUIDE}/Record.json"]
    return forms


def prepare(folder):
    folder = folder.resolve()
    need(not folder.is_relative_to(ROOT.resolve()), "private folder must be outside Nmsdk")
    files, data, revision = materials()
    files = {**files, **editable(files, data, revision)}
    folder.mkdir(mode=0o700, exist_ok=False)
    for name, raw in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as target:
            target.write(raw)
    return {"revision": revision, "forms": {role: len(items) for role, items in data.items()}}


def coverage(form, role, items, revision, sheet=None):
    original = template(role, items, revision, sheet)
    need(type(form) is dict and form.keys() == original.keys() and
         all(form[k] == original[k] for k in ("schema", "revision", "role")) and
         type(form["items"]) is dict and form["items"].keys() == items.keys(), role + " scope")
    if form != original:
        need(type(form["reviewer"]) is str and re.fullmatch("R[0-9]{2,6}", form["reviewer"]) and
             text(form["build"]), role + " reviewer and build")
        if role == "course":
            need(form["consent"] is True and form["sheet"] == sheet and type(form["participant"]) is str and
                 re.fullmatch("P[0-9]{2,6}", form["participant"]), "participant consent and sheet")
    totals = Counter()
    for key, row in form["items"].items():
        blank = original["items"][key]
        need(type(row) is dict and row.keys() == blank.keys(), role + " fields " + key)
        if row == blank:
            totals["pending"] += 1
            continue
        result = row["result"]
        need(result in OUTCOMES[role] and all(text(row[k]) for k in FIELDS[role]), role + " record " + key)
        totals[result] += 1
    return dict(totals)


def check_tree(folder, names):
    """Do not deliver extra files, linked answer keys or another person's records."""
    paths = {Path(name) for name in names}
    dirs = {parent for path in paths for parent in path.parents}
    pending = [Path(".")]
    found = set()
    while pending:
        base = pending.pop()
        current = folder / base
        info = current.lstat()
        need(stat.S_ISDIR(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
             "expected an ordinary review directory")
        for entry in current.iterdir():
            part = base / entry.name
            if part in dirs:
                pending.append(part)
                continue
            need(part in paths, "unexpected file in review directory")
            info = entry.lstat()
            need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                 not getattr(info, "st_file_attributes", 0) & 0x400, "expected a private regular file")
            found.add(part.as_posix())
    need(found == names, "review file inventory")


# Course and specialist forms use a free build label. In a transfer record
# the Nmsdk version and the build configuration are independent fields.
VERSION = re.compile(r"(?:Nmsdk +)?([0-9]+(?:[.][0-9]+){2,3})", re.I | re.ASCII)
MODES = {"release", "debug", "relwithdebinfo", "minsizerel"}


def build_reference(label, mode=None):
    """Comparable version, optional mode and private discriminator for legacy text."""
    label = label.strip()
    if mode is None:
        head, _, tail = label.rpartition(" ")
        if tail.lower() in MODES and VERSION.fullmatch(head.rstrip()):
            label, mode = head.rstrip(), tail
    match = VERSION.fullmatch(label)
    if not match:
        return None, None, (label, mode)
    if mode is None:
        return match[1], None, None
    if mode.strip().lower() in MODES:
        return match[1], mode.strip().lower(), None
    return match[1], None, mode


def compare_builds(course, transfer):
    if not course:
        return "no-course"
    if not course[0] or not transfer[0]:
        return "unknown-version"
    if course[0] != transfer[0]:
        return "different-version"
    if not course[1] or not transfer[1]:
        return "unknown-mode"
    return "same-version-mode" if course[1] == transfer[1] else "different-mode"


class DifferentEdition(ValueError):
    """The supplied pack was prepared for different reviewed assets."""


def inspect(folder):
    files, data, revision = materials()
    check_tree(folder, set(files) | set(editable(files, data, revision)))
    manifest = load(folder / "Manifest.json")
    if isinstance(manifest, dict) and manifest.get("schema") == SCHEMA and manifest.get("assets") != assets.REVIEW:
        raise DifferentEdition("different material edition")
    for name, raw in files.items():
        need((folder / name).read_bytes() == raw, "different material " + name)
    reports, reviewers, participants, builds = {}, set(), set(), set()
    for role in ("science", "methods"):
        form = load(folder / role / "Review.json")
        reports[role] = coverage(form, role, data[role], revision)
        if form["reviewer"]:
            need(form["reviewer"] not in reviewers, "separate specialist reviews")
            reviewers.add(form["reviewer"])
            builds.add(build_reference(form["build"]))
    for sheet in SHEETS:
        path = folder / "observer" / sheet
        chart, record = load(path / "Course.json"), load(path / "Record.json")
        reports["course-" + sheet] = coverage(chart, "course", data["course"], revision, sheet)
        course_ref = build_reference(chart["build"]) if chart["build"] else None
        if course_ref:
            builds.add(course_ref)
        result = check_record(record)
        if record["status"] == "recorded":
            need(record["sheet"] == sheet and chart["participant"] in (None, record["code"]),
                 "transfer session mismatch")
            result["transfer"] = record["review"]["transfer"]
            setup = record["setup"]
            record_ref = build_reference(setup["Nmsdk"], setup["build"])
            builds.add(record_ref)
            result["courseBuild"] = compare_builds(course_ref, record_ref)
        code = chart["participant"] or record["code"]
        if code:
            need(code not in participants, "repeated participant across variants")
            participants.add(code)
        reports["transfer-" + sheet] = result
    versions = {v for v, _, _ in builds if v}
    # Count distinct declarations, not binaries. Do not return labels, paths,
    # program versions, reviewer codes, participant identifiers or quotations.
    return {"revision": revision, "buildCount": len(builds),
            "versionCount": len(versions),
            "unknownVersions": sum(v is None for v, _, _ in builds),
            "unknownModes": sum(v is not None and m is None for v, m, _ in builds),
            "mixedModes": any(len({m for v, m, _ in builds if m and v == k}) > 1 for k in versions),
            "reports": reports}


class PortalMismatch(ValueError):
    """The executable or its resources did not pass the live check."""


def public_resources(exe, snapshot, files):
    """Match the two generated reference books and their reader to the public policy."""
    sys.path[:0] = [str(ROOT / "Scripts/Distribution"), str(ROOT / "Packaging")]
    try:
        import distribution_identity as identity
        import public_profile as profile
    finally:
        del sys.path[:2]
    lock = load(ROOT / "Packaging/Inputs.json")
    policy = profile.read_policy()
    need(profile.content_id("public_inputs.json", profile.POLICY.read_bytes()) == lock["profileSha256"] and
         profile.content_id("public_profile.py", Path(profile.__file__).read_bytes()) == lock["toolSha256"],
         "different distribution policy")
    archive = assets.sha(snapshot.read_bytes())
    binary = exe.read_bytes()
    marker = re.search(re.escape(identity.PREFIX) +
                       rb"NeuroModelerPortal\|(standard|developer)\|([0-9.]+)\|", binary)
    need(marker is not None, "expected the complete public portal")
    kind, version = (s.decode("ascii") for s in marker.groups())
    identity.check_bytes(binary, "NeuroModelerPortal", kind, version, archive)
    with zipfile.ZipFile(snapshot) as source:
        need(assets.sha(source.read("Scripts/Distribution/public_inputs.json")) == lock["profileSha256"],
             "snapshot policy mismatch")
        generated = profile.dictionaries(policy, source.read)
    public = dict(files)
    public["/components.js"] = generated[profile.SCRIPT]
    for name in profile.DOCS:
        public["/components/" + name] = generated[profile.GUIDE + name]
    need({k: assets.sha(v) for k, v in public.items()} == lock["embedded"], "public asset inventory mismatch")
    return public, dict(snapshot=archive, profile=kind, version=version, policy=lock["profileSha256"],
                        exeSha256=assets.sha(binary))


def inspect_portal(folder, exe, snapshot=None):
    # Check the kit first. Never choose an executable from a worksheet or its manifest.
    summary = inspect(folder)
    try:
        files, data, raw = assets.sources(ROOT)
        distribution = {}
        if snapshot is not None:
            files, distribution = public_resources(exe, snapshot, files)
        verified = assets.verify_executable(exe, files, data, raw)
        if distribution:
            need(distribution["exeSha256"] == verified["exeSha256"], "changed public executable")
    except assets.ResourceMismatch:
        raise
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, subprocess.SubprocessError,
            zipfile.BadZipFile) as exc:
        raise PortalMismatch("portal verification failed") from exc
    summary["portal"] = {**distribution, "assets": assets.REVIEW, "exeSha256": verified["exeSha256"],
                         "requests": {k: len(v) for k, v in verified["served"].items()}}
    return summary


def inspect_kit(folder, sheet, archive):
    """Match the exact tested ZIP and its worksheet without extracting or running any file."""
    summary = inspect(folder)
    evidence = load(DOC / "ParticipantKits.json")
    if summary["revision"] != evidence["revision"] or evidence["assets"] != assets.REVIEW:
        raise DifferentEdition("participant kit")
    kit = evidence["kits"][sheet]
    need(archive.is_file() and archive.stat().st_size == kit["bytes"], "unexpected ZIP size")
    raw = archive.read_bytes()
    need(assets.sha(raw) == kit["sha256"], "unexpected participant kit")
    worksheet = folder / "handouts" / sheet / f"Participant-{sheet}.ru.md"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(len(z.namelist()) == kit["files"] and assets.lf(z.read("Task.md")) == worksheet.read_bytes(),
             "wrong worksheet")
        need(assets.sha(z.read("Service/NeuroModelerPortal.exe")) == evidence["portal"], "wrong portal")
    return dict(summary, kit=dict(sheet=sheet, sha256=kit["sha256"], portal=evidence["portal"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", type=Path, help="create a new private directory outside the source tree")
    mode.add_argument("--inspect", type=Path, help="count entries only, including pending and adverse findings")
    parser.add_argument("--portal", type=Path, help="with --inspect, run the selected portal in two temporary modes")
    parser.add_argument("--public-snapshot", type=Path,
                        help="source ZIP used to build the standard or Developer public portal")
    parser.add_argument("--participant-kit", nargs=2, metavar=("SHEET", "ZIP"),
                        help="with --inspect, match the tested Windows participant archive to F or G")
    args = parser.parse_args()
    if args.participant_kit and (not args.inspect or args.portal or args.participant_kit[0] not in SHEETS):
        parser.error("--participant-kit needs --inspect, sheet F or G and a ZIP, without --portal")
    if args.public_snapshot and not args.portal:
        parser.error("--public-snapshot requires --portal")
    if args.portal and not args.inspect:
        parser.error("--portal requires --inspect")
    try:
        if args.participant_kit:
            sheet, archive = args.participant_kit
            result = inspect_kit(args.inspect, sheet, Path(archive))
        elif args.portal:
            result = inspect_portal(args.inspect, args.portal, args.public_snapshot)
        else:
            result = prepare(args.prepare) if args.prepare else inspect(args.inspect)
    except assets.ResourceMismatch as exc:
        print("Portal resource differs from the reviewed edition: " + exc.route, file=sys.stderr)
        return 1
    except PortalMismatch:
        print("Portal verification failed. Check the program, its data folder and the reviewed edition.",
              file=sys.stderr)
        return 1
    except DifferentEdition:
        print("Review assets differ. Keep existing forms and prepare a new folder for this edition.", file=sys.stderr)
        return 1
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        # Private worksheets can contain quotations or identifying details.
        if args.participant_kit:
            print("Check the selected F or G worksheet, ZIP checksum and review folder.", file=sys.stderr)
        else:
            print("Review input failed verification (" + type(exc).__name__ + ").", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
