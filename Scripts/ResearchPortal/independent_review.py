"""Prepare separate offline review materials and check coverage. Never grant acceptance."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

import portal_assets as assets
import test_science_sources as sources
from transfer_check import ROOT, DOC as TRANSFER, check_record, load, need, text

DOC = ROOT / "Docs/ResearchPortal"
SCHEMA = "nm-independent-review/1"
SHEETS = ("F", "G")
PILOTS = {
    "Fig5": ("pulse", "event", "peak", "claim"),
    "Iris2022": ("minimum", "errors", "changes", "sample"),
}
DEVELOPER = ("devEnd", "devLevel", "devCount", "devWidth", "devMismatch", "devBoundary", "devValidation")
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
    science["30.05"]["archive"] = assets.decode((ROOT / "App/ResearchPortal/data/Iris2022.json").read_bytes())
    methods["30.05"]["comparison"] = {
        "route": "#research/30.05", "object": 61, "stages": ["05", "06"],
        "input": 5, "unit": "ms", "otherClass": 134,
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
    for key in DEVELOPER:
        case(methods, "10-" + key, {"topic": "10", "element": key})
    case(observed, "10", {"title": "Разработка собственного компонента на C++"})
    return observed


def materials():
    web, _, _ = assets.sources(ROOT)
    science, methods = publications(web)
    observed = course(web, methods)
    data = {"science": science, "methods": methods, "course": observed}
    files = {f"{role}/Materials.json": encode(entries) for role, entries in data.items()}
    files["Instructions.md"] = (DOC / "IndependentReview.md").read_bytes()
    for sheet in SHEETS:
        name = f"Participant-{sheet}.ru.md"
        files[f"handouts/{sheet}/{name}"] = (TRANSFER / name).read_bytes()
    originals = [TRANSFER / name for name in ("Protocol.ru.md", "Record.ru.md", "Observer.ru.md",
                                              "Record.json", "Reference.json")]
    originals.extend(DOC / name for name in ("Fig5Method.md", "Fig5Pilot.md", "IrisSources.md", "IrisPilot.md",
                                             "IrisPairs.md", "IrisPairs.json"))
    files = {path: assets.lf(content) for path, content in files.items()}
    manifest = {"schema": SCHEMA, "assets": assets.REVIEW,
                "originals": {p.relative_to(ROOT).as_posix(): assets.sha(assets.lf(p.read_bytes()))
                              for p in originals},
                "sha256": {path: assets.sha(raw) for path, raw in sorted(files.items())}}
    files["Manifest.json"] = encode(manifest)
    return files, data, assets.sha(files["Manifest.json"])


def template(role, entries, revision, sheet=None):
    form = {"schema": SCHEMA, "revision": revision, "role": role, "reviewer": None, "build": None}
    if role == "course":
        form.update(sheet=sheet, participant=None, consent=None)
    form["items"] = {key: dict.fromkeys(("result", *FIELDS[role])) for key in entries}
    return form


def prepare(folder):
    folder = folder.resolve()
    need(not folder.is_relative_to(ROOT.resolve()), "private folder must be outside Nmsdk")
    files, data, revision = materials()
    for role in ("science", "methods"):
        files[f"{role}/Review.json"] = encode(template(role, data[role], revision))
    for sheet in SHEETS:
        files[f"observer/{sheet}/Course.json"] = encode(template("course", data["course"], revision, sheet))
        files[f"observer/{sheet}/Record.json"] = (TRANSFER / "Record.json").read_bytes()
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


def inspect(folder):
    files, data, revision = materials()
    for name, raw in files.items():
        need((folder / name).read_bytes() == raw, "different material " + name)
    reports, reviewers, participants, builds = {}, set(), set(), set()
    for role in ("science", "methods"):
        form = load(folder / role / "Review.json")
        reports[role] = coverage(form, role, data[role], revision)
        if form["reviewer"]:
            need(form["reviewer"] not in reviewers, "separate specialist reviews")
            reviewers.add(form["reviewer"])
            builds.add(form["build"])
    for sheet in SHEETS:
        path = folder / "observer" / sheet
        chart, record = load(path / "Course.json"), load(path / "Record.json")
        reports["course-" + sheet] = coverage(chart, "course", data["course"], revision, sheet)
        result = check_record(record)
        if record["status"] == "recorded":
            need(record["sheet"] == sheet and chart["participant"] in (None, record["code"]),
                 "transfer session mismatch")
            result["transfer"] = record["review"]["transfer"]
        code = chart["participant"] or record["code"]
        if code:
            need(code not in participants, "repeated participant across variants")
            participants.add(code)
        if chart["build"]:
            builds.add(chart["build"])
        reports["transfer-" + sheet] = result
    return {"revision": revision, "buildCount": len(builds), "reports": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", type=Path, help="create a new private directory outside the source tree")
    mode.add_argument("--inspect", type=Path, help="count entries only, including pending and adverse findings")
    args = parser.parse_args()
    try:
        result = prepare(args.prepare) if args.prepare else inspect(args.inspect)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        # Private worksheets can contain quotations or identifying details.
        print("Review input failed verification (" + type(exc).__name__ + ").", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
