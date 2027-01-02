"""Replay the three archived 0.0.0.7 measurements. Never run a model or extract a ZIP."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

LEDGER = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal/DeliveryEvidence.json"
PROGRAM = {"save": "NeuroModelerConsole", "console": "NeuroModelerConsole", "gui": "NeuroModeler",
           "inspect": "NeuroModelerConsole", "registry": "PublicRegistryProbe"}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(blob, expected, label):
    require(sha256(blob).hexdigest() == expected, label)
    return blob


def signal(blob, variant):
    level = {"control": 0.75, "half": 0.375}[variant]
    rows = [list(map(float, s.split())) for s in blob.decode("ascii").splitlines() if s.strip()]
    require(rows == [[n, n / 1000, level if n % 8 in (2, 3, 4) else 0] for n in range(24)], "pulse")
    return blob.replace(b"\r\n", b"\n")


def check_runs(read, runtime, binaries, variants, windows):
    runs = runtime["runs"]
    require(len(runs) == 11 and len({row["pid"] for row in runs.values()}) == 11, "process count")
    for name, run in runs.items():
        require(run["exit"] == int(name == "standard"), name)
        pinned(read(name + ".log"), run["logSha256"], name)
    standard = runs["standard"]
    require(standard["missing"] and standard["after"] == standard["inputs"] == runtime["example"], "missing class")
    signals = {}
    for version, v in variants.items():
        for action, app in PROGRAM.items():
            label = version + "-" + action
            row = runs[label]
            require(row["binary"] == binaries[version][app], label + " image")
            if action == "registry":
                require(row["classes"] == (325 if windows else 322), "registry")
            if action in ("save", "console", "gui"):
                data = pinned(read(label + ".txt"), row["traceSha256"], label)
                pinned(data, v["windowsSha256" if windows else "linuxSha256"], "reference")
                signals[label] = signal(data, version)
    require(len(signals) == 6, "signal count")
    return signals


def verify(folder):
    ledger = json.loads(LEDGER.read_bytes())
    proof, variants = ledger["relink"], ledger["privateBuild"]["variants"]
    win, linux = proof["Win"], proof["Linux"]
    base = folder / "developer06"
    windows = base / "trial01/report"
    runtime = json.loads(pinned((windows / "runtime.json").read_bytes(), win["runtime"], "runtime"))
    builds, sources = {}, {}
    for i, variant in enumerate(("control", "half")):
        result = json.loads(pinned((base / variant / "result.json").read_bytes(), win["buildReports"][i], variant))
        require(result["approved"] == win["recipe"] and result["layout"] == win["layout"], "Windows input")
        sources[variant] = result["sources"]
        builds[variant] = {app: item["link"]["binarySha256"] for app, item in result["builds"].items()}
    reference = check_runs(lambda name: (windows / name).read_bytes(), runtime, builds, variants, True)
    for host, name, number in (("L12", "developer05", "02"), ("L11", "developer07", "01")):
        path = folder / name / "observations.zip"
        with path.open("rb") as stream:
            require(sha256(stream.read()).hexdigest() == linux[host], host)
            with ZipFile(stream) as archive:
                read = archive.read
                run = "r" + number + "/report/"
                record = json.loads(read(run + "runtime.json"))
                both = json.loads(read("b" + number + "/paired.json"))
                require(both["manifest"] == record["manifest"] == linux["manifest"], "Linux input")
                require(record["example"] == runtime["example"] and record["plugin"] == linux["offscreen"], "inputs")
                for step in (both, record):
                    env = step["isolation"]
                    require(env["network"] == "lo" and not env["oldTreeVisible"] and not env["systemQtRuntime"],
                            "isolation")
                images = {}
                for variant, row in both["trials"].items():
                    require(row["source"] == sources[variant], "source")
                    require(row["subjectSha256Lf"] == variants[variant]["headerLf"], "component")
                    images[variant] = {app: item["binarySha256"] for app, item in row["targets"].items()}
                    require(images[variant] == linux["variants"][variant]["binary"], "linked images")
                actual = check_runs(lambda key: read(run + key), record, images, variants, False)
                require(actual == reference, "platform comparison")
    return dict(hosts=3, launches=33, signals=18, samples=432, matchingLinuxImages=6, productExecuted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--local-test", action="store_true", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    print(json.dumps(verify(parser.parse_args().evidence), sort_keys=True))
