"""Verify the installed SDK experiments offline. Never launch, install or extract."""
import argparse
import json
from pathlib import Path

if __package__:
    from .check_trials import LEDGER, check_runs, pinned, require
else:
    from check_trials import LEDGER, check_runs, pinned, require


def read_json(path, expected):
    return json.loads(pinned(path.read_bytes(), expected, path.name))


def check_manifest(folder, proof):
    rows = pinned((folder / "report.sha256").read_bytes(), proof["manifest"], "manifest")
    names = set()
    for line in rows.decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = (folder / name).resolve(strict=True)
        require(path.is_relative_to(folder.resolve()) and path not in names, "report path")
        names.add(path)
        pinned(path.read_bytes(), digest, name)
    require(len(names) == proof["fileCount"], "report count")


def full_trial(folder, ledger, windows):
    info = ledger["installedSdk"]
    platform = "Win" if windows else "Linux"
    proof, media = info[platform], info["media"][platform]
    check_manifest(folder, proof)
    root = folder / "Run02" if windows else folder
    trial = root / "trial01" if windows else root
    report = read_json(trial / ("review.json" if windows else "summary.json"), proof["summary"])
    logs = trial / "report"
    runtime = read_json(logs / "runtime.json", proof["runtime"])
    variants = ledger["privateBuild"]["variants"]
    original = ledger["windowsRelink09"] if windows else ledger["relink"]["Linux"]
    if windows:
        require(report["beforeAfterIdentical"] and report["checkOnly"] and runtime["desktopClosed"], "check")
        require(report["baseFiles"] == proof["base"] and report["allFiles"] == proof["total"], "files")
        require(report["runtime"] == proof["runtime"] and report["sampleCount"] == proof["samples"], "report")
        require(report["externalOffscreen"] == runtime["kit"]["plugin"], "plugin")
        full, pin = report["full"], report["pin"]
    else:
        require(report["setupChecksIdentical"] and report["files"] ==
                dict(install=proof["base"], developer=proof["total"], check=proof["total"], after=proof["total"]),
                "files")
        require(report["runtimeSha256"] == proof["runtime"] and report["samples"] == proof["samples"], "report")
        require(report["externalOffscreen"] == runtime["plugin"] == original["offscreen"], "plugin")
        env = runtime["isolation"]
        require(env["network"] == "lo" and not any(env[k] for k in
                ("kitVisible", "oldTreeVisible", "systemQtHeaders", "systemQtRuntime")), "isolation")
        full, pin = report["delivery"]["Full"], report["delivery"]["layout"]
    require((full, pin) == (media["Full"]["sha256"], media["layoutSha256"]), "medium")
    require(runtime["externalSystemToolchainRequired"] and not runtime["releaseAuthorized"], "scope")
    require(runtime["runs"]["standard"]["missing"] == "NCoursePulse", "missing class")
    images = {}
    for version, variant in variants.items():
        path = root / version / "Build" / ("result.json" if windows else "build.json")
        result = read_json(path, proof["builds"][version])
        if windows:
            row = report["reports"][version]
            require(row["result"] == proof["builds"][version] and row["kitFiles"] == media["members"], "inputs")
            require(row["component"] == result["sources"]["NCoursePulse.h"], "component")
            require(result["approved"] == original["approval"] == runtime["kit"]["approved"], "recipe")
            require(result["layout"] == original["layout"] == media["originalLayout"], "original layout")
            images[version] = {app: item["link"]["binarySha256"] for app, item in result["builds"].items()}
        else:
            require(report["variants"][version]["build"] == proof["builds"][version], "inputs")
            require(result["manifest"] == original["manifest"] == runtime["manifest"], "recipe")
            require(result["subjectSha256Lf"] == variant["headerLf"], "component")
            images[version] = {app: item["binarySha256"] for app, item in result["targets"].items()}
            require(images[version] == original["variants"][version]["binary"], "reference images")
        require(set(images[version]) == {"NeuroModeler", "NeuroModelerConsole", "PublicRegistryProbe"}, "targets")
    signals = check_runs(lambda name: (logs / name).read_bytes(), runtime, images, variants, windows)
    return runtime["example"], signals


def lite_trial(folder, info):
    proof, media = info["LiteLinux"], info["media"]["Linux"]
    raw = pinned((folder / "run01/trace.jsonl").read_bytes(), proof["first"], "standalone trial")
    error, = [r for r in map(json.loads, raw.splitlines()) if r["operation"] == "diagnostic"]
    require(error["code"] == proof["exit"] == 127 and proof["diagnostic"] in error["diagnostic"], "loader")
    report = read_json(folder / "run03/summary.json", proof["summary"])
    pinned((folder / "run03/trace.jsonl").read_bytes(), proof["trace"], "HTTPS log")
    env = report["environment"]
    require(report["success"] and not report["systemTrustModified"] and not env["standalone"], "scope")
    require(env["onlyLoopback"] and env["supportFromBase"] == proof["supplied"], "libraries")
    require(env["pin"] == media["layoutSha256"], "medium")
    check_downloads(report, proof, media)


def check_downloads(report, proof, media):
    require(report["operations"] == proof["operations"], "operations")
    require([r["files"] for r in report["checks"]] == proof["files"] and
            all(r["allModes"] and r["allSha256"] for r in report["checks"]), "installed files")
    requests = report["successfulRequests"]
    require(len(requests) == 4, "requests")
    for item, name in zip(requests, ("base", "developer") * 2):
        part = media["parts"][name]
        require(item == dict(bytes=part["size"], sha256=part["sha256"], path=part["path"], tls="TLSv1.3"), name)


def verify(windows, linux, lite):
    ledger = json.loads(LEDGER.read_bytes())
    reference = full_trial(windows, ledger, True)
    require(full_trial(linux, ledger, False) == reference, "platform comparison")
    lite_trial(lite, ledger["installedSdk"])
    return dict(launches=22, signals=12, samples=288, matchingPairs=6,
                standaloneLiteLinux=False, cleanSystem=False, productExecuted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--local-test", action="store_true", required=True)
    for platform in ("windows", "linux", "lite"):
        parser.add_argument("--" + platform, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.windows, args.linux, args.lite), sort_keys=True))
