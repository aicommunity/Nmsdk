"""Compare the IrisOrder archive and optional supplied outputs. This verifier never starts the solver."""
import argparse
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

import iris_measure as measurement
import iris_protocol as iris
from iris_protocol import digest, require

ORDER = iris.PROFILE.with_name("IrisOrder")
RUNS = iris.ROOT / "Reports/StructTrainClassic/EremenkoTraining/runs.json"
PROFILE_SHA = "5907026c1432500c28bdba2776d17fa4176ca97fc9d42cd74c8713d3e1742f72"
ORDER_SHA = "1bcf8b3372cb89f172cb0d265f56b5afe7827699bfb4004ae24b4b0252198439"
CHANGES = [[2, 60, 0, 1], [6, 134, 1, 0], [11, 62, 0, 1], [14, 62, 0, 1], [14, 96, 1, 0]]


def check_profile(folder):
    files = {k: (folder/k).read_bytes() for k in iris.FILES}
    for xml in ("Model_00.xml", "Parameters_00.xml"):
        params = ET.fromstring(files[xml]).findall("Model/Components/Subject/Parameters")
        require(len(params) == 1 and params[0].findtext("HistoricalCompatibility") == "1" and
                params[0].findtext("ExperimentNum") == "4", f"{xml}: expected IrisOrder mode 1 and protocol 4")
    require(digest(b"\0".join(v.replace(b"\r\n", b"\n") for v in files.values())) == PROFILE_SHA,
            "IrisOrder: incorrect files or inputs")
    return {k: digest(v) for k, v in files.items()}


def control_rows(runs, archive):
    pairs = []
    observed = []
    for key in ("all150", "order150"):
        run = runs[key]["sequence"]
        iris.fields(run, key, case=key, exit=0)
        rows = run["stages"]
        require(len(rows) == 14, f"{key}: expected 14 stages")
        for stage, (row, reference) in enumerate(zip(rows, archive), 1):
            require(row["graph"] == reference["D"]+reference["S"] and all(type(x) is int for x in row["graph"]),
                    f"{key} stage {stage}: different structure")
            bits = row["bits"]
            require(isinstance(bits, str) and re.fullmatch("[01]{150}", bits), f"{key}: invalid bits")
            fp = (bits[:50]+bits[100:]).count("1")
            fn = bits[50:100].count("0")
            iris.fields(row, key, fp=fp, fn=fn)
            if key == "all150":
                require(bits == reference["bits"], "all150 does not match the author record")
                continue
            observed.append(dict(D=row["graph"][:5], S=row["graph"][5:], bits=bits))
            for n, (a, b) in enumerate(zip(bits, reference["bits"]), 1):
                if a != b:
                    pairs.append([stage, n, int(a), int(b)])
    require(pairs == CHANGES, "Wrong individual responses in order150")
    canonical = "".join(",".join(map(str, r["D"]))+"|"+",".join(map(str, r["S"]))+"|"+r["bits"]+"\n"
                        for r in observed)
    require(digest(canonical.encode()) == ORDER_SHA, "IrisOrder: unrecognized protocol")
    return observed


def verify(project=None, review=None):
    ref = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    catalog = iris.read_json(iris.CATALOG, "catalog")
    entries = [r for r in catalog["projects"] if r["name"] == "IrisOrder"]
    require(len(entries) == 1, "Missing or duplicate IrisOrder")
    iris.fields(entries[0], "IrisOrder", protocol=4, compatibility=1, target="51", additional="61", stages=14,
                fromUnit=True, limit=1463, action="epochs", path="StructuralTraining/Catalog/Profiles/IrisOrder/project.ini")
    check_profile(ORDER)
    runs = iris.read_json(RUNS, "independent controls")
    rows = control_rows(runs, ref["stages"])
    saved = runs["order150"]["sequence"]["stages"]
    result = dict(compatibility=1, protocol=4, profileSha256=PROFILE_SHA, recordsSha256=ORDER_SHA,
                  archiveSha256=iris.RECORDS_SHA, equalStructure=140, equalResponses=2095,
                  changes=CHANGES, errors=[row["fp"]+row["fn"] for row in saved], newRun=False)
    if review:
        require(measurement.read_list(review) == saved, "IrisOrder: website record differs")
        result["reviewSha256"] = digest(review.read_bytes())
    if project:
        inputs = check_profile(project)
        require({f.name for f in project.glob("output_data*.txt")} == set(measurement.NAMES), "Missing outputs")
        outputs = {k: (project/k).read_bytes() for k in measurement.NAMES}
        observed = [measurement.read_console(data, name) for name, data in outputs.items()]
        for n, (actual, expected) in enumerate(zip(observed, rows), 1):
            require(actual == expected, f"IrisOrder stage {n}: supplied output differs")
        result.update(outputsVerified=True, inputs=inputs, outputs={k: digest(v) for k, v in outputs.items()})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    parser.add_argument("--review", type=Path)
    print(json.dumps(verify(**vars(parser.parse_args()))))
