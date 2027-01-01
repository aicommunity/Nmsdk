"""Recheck the two Qt 6 Linux media and their recorded host trials without executing them."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

if __package__:
    from .check_trials import LEDGER, pinned, require
    from .check_installed_sdk import check_downloads, read_json
else:
    from check_trials import LEDGER, pinned, require
    from check_installed_sdk import check_downloads, read_json


def measure(path):
    digest = sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return dict(size=size, sha256=digest.hexdigest())


def launch_sequence(report, index, qt):
    requests = report["launches"]
    require(len(requests) == 3, "launch count")
    for item, name in zip(requests, ("console", "developer-console", "console")):
        require(item["role"] == name and item["exit"] == 0 and item["programUnchanged"], "launch")
        prefix = "Bin/Platform/" + ("Linux/" if name == "console" else "Developer-Linux/")
        binary = prefix + "NeuroModelerConsole"
        require(item["version"] == "NeuroModelerConsole " + index["version"], "version")
        require(item["binary"] == binary and item["binarySha256"] == index["files"][binary]["sha256"], "binary")
        require(item["setupQt"] == qt, "host Qt")
        files = [prefix + "lib/" + lib for lib in ("libQt6Core.so.6", "libQt6SerialPort.so.6")]
        require(item["qt6"] == {p: index["files"][p]["sha256"] for p in files}, "program Qt")


def verify(media, trials):
    ledger = json.loads(LEDGER.read_bytes())
    original = ledger["installedSdk"]
    reference = original["media"]["Linux"]
    proof = ledger["linuxHostSetup"]
    pairs = pinned((media / "pair.log").read_bytes(), proof["pairLog"], "launcher check")
    for kind in ("Console", "Wizard"):
        item = proof[kind]
        root = media / kind
        for filename, record in (("Lite", item["Lite"]), ("Full", item["Full"]), *reference["parts"].items()):
            require(measure(root / (filename + ".zip")) == dict(size=record["size"], sha256=record["sha256"]),
                    filename)
        raw = pinned((root / "layout.json").read_bytes(), item["layoutSha256"], "layout")
        index = json.loads(raw)
        require(index["parts"] == reference["parts"] and index["target"] == reference["target"], "payload")
        with ZipFile(root / "Lite.zip") as archive:
            require(archive.namelist() == ["NeuroModelerSetup", "layout.json"], "Lite")
            require(archive.read("layout.json") == raw, "index")
            require(archive.getinfo("NeuroModelerSetup").external_attr >> 16 == 0o100755, "setup mode")
            pinned(archive.read("NeuroModelerSetup"), item["installer"]["sha256"], "installer")
        expect = f'{kind} local-test {item["layoutSha256"]} {item["launcherPair"]} 0o755'
        require(expect in pairs.decode("ascii").splitlines(), "launcher")
        folder = trials / item["trial"]
        report = read_json(folder / "summary.json", item["summary"])
        pinned((folder / "trace.jsonl").read_bytes(), item["trace"], "HTTPS log")
        env = report["environment"]
        require(report["success"] and not report["systemTrustModified"] and env["standalone"], "independence")
        require(env["onlyLoopback"] and not env["supportFromBase"] and env["hasLaunch"], "host")
        require(env["image"] == item["installer"]["sha256"] and env["pin"] == item["layoutSha256"], "medium")
        require(report["spec"]["files"]["Lite.zip"] == [item["Lite"]["size"], item["Lite"]["sha256"]], "input")
        check_downloads(report, original["LiteLinux"], reference)
        launch_sequence(report, index, item["setupQt"])
    return dict(standaloneHostInstallers=2, versionChecks=6, localHttps=True, productExecuted=False,
                independentUser=False, cleanSystem=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--local-test", action="store_true", required=True)
    parser.add_argument("--media", type=Path, required=True)
    parser.add_argument("--trials", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.media, args.trials), sort_keys=True))
