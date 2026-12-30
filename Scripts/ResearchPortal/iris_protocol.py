"""Verify the stored Iris2022 protocol. No solver, live outputs or external sources are read."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "Bin/Configs/StructuralTraining/Catalog/catalog.json"
PROFILE = CATALOG.parent / "Profiles/Iris2022"
ARCHIVE = ROOT / "App/ResearchPortal/data/Iris2022.json"
CONTROL = ROOT / "Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json"
FILES = ("input_data.txt", "Interface.xml", "Model_00.xml", "Parameters_00.xml", "project.ini", "README.md")

# Table 1, p. 5, DOI 10.1088/1742-6596/2388/1/012036. The separate mean-pattern
# result (20 errors) is not a fifteenth stage or an individual response vector.
PUBLISHED = [28, 20, 13, 12, 12, 8, 10, 18, 26, 37, 43, 49, 50, 43]
# training_exit.iris: LF, NUL separators. SourceCheck.json: Iris.canonical, see Archives.md.
PROFILE_SHA = "a31cdd026679f297deb594cadb10557544fca56b6063154b4b7d7efcb44814ab"
RECORDS_SHA = "79d93a191938afe9701306d75a9bb81fcd8c520249f149037dd83c675d310b31"
# The saved NeuroModeler run additionally contains a 92-step diagnostic training history.
CONTROL_SHA = "33fa16bdd73334367f684102be27a9fcbf89dde24024a381097d66e2d243c57b"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def read_json(path, source):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"duplicate key {key}")
            obj[key] = value
        return obj

    def invalid(value):
        raise ValueError(f"nonfinite number {value}")

    try:
        obj = json.loads(path.read_bytes(), object_pairs_hook=unique, parse_constant=invalid)
        require(isinstance(obj, dict), "expected an object")
        return obj
    except (OSError, ValueError) as exc:
        raise ValueError(f"{source} ({path}): {exc}") from exc


def fields(obj, source, **expected):
    require(isinstance(obj, dict), f"{source}: expected an object")
    for key, value in expected.items():
        require(type(obj.get(key)) is type(value) and obj[key] == value,
                f"{source}: expected {key}={value!r}")


def series(values, source):
    require(isinstance(values, list) and len(values) == 14, f"{source}: expected 14 published totals")
    for i, (actual, expected) in enumerate(zip(values, PUBLISHED), 1):
        require(type(actual) is int and actual == expected,
                f"{source}: table 1 stage {i} expected {expected} errors, got {actual!r}")


def project_entry(catalog):
    fields(catalog, "catalog", version=1, withResults=True)
    entries = [p for p in catalog["projects"] if p["name"] == "Iris2022"]
    require(len(entries) == 1, "catalog: expected exactly one Iris2022 project")
    project = entries[0]
    fields(project, "catalog Iris2022", model="NNeuronLearner", subject="Subject", protocol=4,
           compatibility=2, target="51", additional="61", stages=14, fromUnit=True, limit=1462,
           action="epochs", path="StructuralTraining/Catalog/Profiles/Iris2022/project.ini")
    refs = project["references"]
    require(len(refs) == 2 and {r["kind"] for r in refs} == {"paper", "control"},
            "catalog Iris2022: expected separate paper and control totals")
    for ref in refs:
        label = "catalog " + ref["kind"]
        rows = ref["values"]
        require(len(rows) == 1 and rows[0]["key"] == "series", f"{label}: missing series")
        series(rows[0]["value"], label)
        require(rows[0]["display"].split() == list(map(str, PUBLISHED)), f"{label}: misleading display")
    return project


def pattern(text, source):
    try:
        values = [float(token) for token in text.split()]
    except ValueError as exc:
        raise ValueError(f"{source}: invalid delay") from exc
    require(len(values) == 5 and all(0 <= x <= .2 for x in values) and values[-1] == .2,
            f"{source}: expected five delays with calibration last (0.2 s)")
    return values


def check_xml(name, content, rows):
    try:
        subjects = ET.fromstring(content).findall("Model/Components/Subject")
    except ET.ParseError as exc:
        raise ValueError(f"{name}: {exc}") from exc
    require(len(subjects) == 1 and subjects[0].get("Class") == "NNeuronLearner",
            f"{name}: expected one Subject of class NNeuronLearner")

    def parameter(key):
        nodes = subjects[0].findall("Parameters/" + key)
        require(len(nodes) == 1 and nodes[0].text, f"{name}: missing or duplicate {key}")
        return nodes[0]

    for key, value in (("HistoricalCompatibility", "2"), ("ExperimentMode", "1"), ("ExperimentNum", "4"),
                       ("NumInputDendrite", "5"), ("DendriteLength", "1 1 1 1 1"), ("NumSynapse", "1 1 1 1 1")):
        require(parameter(key).text == value, f"{name}: expected {key}={value}")
    for key, index in (("InputPattern", 51), ("AdditionalInputPattern", 61)):
        node = parameter(key)
        require(node.get("Rows") == "5" and node.get("Cols") == "1"
                and pattern(node.text, f"{name} {key}") == rows[index-1],
                f"{name}: {key} differs from Iris row {index}")


def profile_inputs(folder, catalog, project):
    require({p.name for p in folder.iterdir()} == set(FILES), "Iris2022 profile must contain exactly six files")
    files = {f: (folder / f).read_bytes().replace(b"\r\n", b"\n") for f in FILES}
    lines = files["input_data.txt"].decode("ascii").splitlines()
    require(len(lines) == len(catalog["iris"]) == 150, "input_data.txt and catalog must have 150 rows")
    rows = []
    for index, (line, obj) in enumerate(zip(lines, catalog["iris"]), 1):
        source = f"Iris row {index}"
        values = pattern(line, source)
        fields(obj, source, id=index, **{"class": (index-1)//50 + 1})
        require(isinstance(obj["pattern"], list) and all(type(x) in (float, int) for x in obj["pattern"])
                and obj["pattern"] == values, f"{source}: input delays differ from catalog")
        rows.append(values)
    for name in ("Model_00.xml", "Parameters_00.xml"):
        check_xml(name, files[name], rows)
    hashes = project["files"]
    require(set(hashes) == set(FILES), "catalog: expected six Iris2022 file hashes")
    for name in FILES:
        require(hashes[name] == digest(files[name]), f"catalog: changed {name} (LF)")
    require(digest(b"\0".join(files.values())) == PROFILE_SHA, "Unexpected Iris2022 profile digest")
    return files["input_data.txt"]


def structure(record, source):
    for key in ("D", "S"):
        values = record[key]
        require(isinstance(values, list) and len(values) == 5 and all(type(x) is int and x > 0 for x in values),
                f"{source}: expected five positive integers in {key}")


def check_history(control, inputs):
    fields(control, "control", profile="Iris2022", primaryIterations=22,
           inputSHA256=digest(inputs.replace(b"\n", b"\r\n")))
    training = control["training"]
    require(isinstance(training, list) and len(training) == 22 + 14 * 5, "control: expected 92 training steps")
    # Each completed validation block occupies 150 windows and one transition tick.
    for i, row in enumerate(training, 1):
        source = f"control training step {i}"
        structure(row, source)
        blocks = max(0, (i-23)//5)
        require(type(row["time"]) in (int, float) and row["time"] == (1333*i + (150*1333 + 1)*blocks)/2000,
                f"{source}: wrong model time")
    fields(control, "control", trainingSeconds=92*1333/2000, modelSeconds=((92+2100)*1333+14)/2000)


def verify_records(project, archive, control):
    fields(archive, "archive", kind="archive", version=1, initial=51, additional=61)
    require(set(archive) == {"kind", "version", "initial", "additional", "authorRecords", "publishedErrors"},
            "Unexpected archive fields")
    series(archive["publishedErrors"], "archive")
    sources = {"archive": archive["authorRecords"], "catalog": project["recorded"], "control": control["stages"]}
    for source, rows in sources.items():
        require(isinstance(rows, list) and len(rows) == 14, f"{source}: expected all 14 stages")

    stages, canonical = [], []
    for i, total in enumerate(PUBLISHED, 1):
        original = sources["archive"][i-1]
        for source, rows in sources.items():
            row, label = rows[i-1], f"{source} stage {i}"
            expected = {"D", "S", "bits"} | ({"stage", "fp", "fn"} if source == "control" else set())
            require(isinstance(row, dict) and set(row) == expected, f"{label}: unexpected stage fields")
            structure(row, label)
            bits = row["bits"]
            require(isinstance(bits, str) and re.fullmatch("[01]{150}", bits), f"{label}: expected 150 decisions")
            fp, fn = bits[:50].count("1") + bits[100:].count("1"), bits[50:100].count("0")
            require(fp + fn == total, f"{label}: {fp} fp + {fn} fn differs from table 1 ({total})")
            if source == "control":
                fields(row, label, stage=i, fp=fp, fn=fn)
            for key in ("D", "S", "bits"):
                if row[key] != original[key]:
                    j = next(j for j, (a, b) in enumerate(zip(original[key], row[key]), 1) if a != b)
                    raise ValueError(f"{label}: {key} at position {j} differs from archive")
        group = control["training"][22+(i-1)*5:22+i*5]
        require(all(item["D"] == row["D"] for item in group) and group[-1]["S"] == row["S"],
                f"control stage {i}: inconsistent training history")
        stages.append(dict(row, errors=total, response51=int(bits[50]), response61=int(bits[60])))
        canonical.append(",".join(map(str, row["D"])) + "|" + ",".join(map(str, row["S"])) + "|" + bits + "\n")

    require([s["response51"] for s in stages] == [1]*8 + [0]*6, "Unexpected response trajectory for Iris 51")
    require([s["response61"] for s in stages] == [0]*5 + [1]*9, "Unexpected response trajectory for Iris 61")
    require(digest("".join(canonical).encode("ascii")) == RECORDS_SHA,
            "Iris.canonical differs from independently checked author records")
    return stages


def verify(profile: Path, catalog: Path, archive: Path, control: Path):
    """Return a JSON-ready protocol summary, or raise ValueError. Row and stage IDs start at one."""
    try:
        catalog_data = read_json(catalog, "catalog")
        project = project_entry(catalog_data)
        inputs = profile_inputs(profile, catalog_data, project)
        saved = read_json(control, "control")
        check_history(saved, inputs)
        stages = verify_records(project, read_json(archive, "archive"), saved)
        content = json.dumps(saved, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        require(digest(content.encode()) == CONTROL_SHA, "Saved Iris2022 control history or identity changed")
    except (OSError, KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError(f"Invalid Iris2022 protocol file or field: {exc}") from exc
    changed = [i for i, (a, b) in enumerate(zip(stages[3]["bits"], stages[4]["bits"]), 1) if a != b]
    require(changed == [54, 57, 73, 78, 94, 134], "Wrong changes between stages 4 and 5")
    return dict(version=1, protocol=4, compatibility=2, initial=51, additional=61, patterns=150, inputs=5,
                decisions=2100, structures=140, publishedErrors=PUBLISHED.copy(), stages=stages, first61=6, lost51=9,
                equalTotals=dict(stages=[4, 5], errors=12, changed=changed),
                profileSha256=PROFILE_SHA, inputSha256=digest(inputs), recordsSha256=RECORDS_SHA)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key, path in (("profile", PROFILE), ("catalog", CATALOG), ("archive", ARCHIVE), ("control", CONTROL)):
        parser.add_argument("--"+key, type=Path, default=path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(**vars(args)), separators=(",", ":")))
    except ValueError as exc:
        parser.error(str(exc))
