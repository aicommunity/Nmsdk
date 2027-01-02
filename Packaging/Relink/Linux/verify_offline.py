"""Recheck archived Developer trials from raw files. Does not launch installed programs."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import tarfile


HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[2] / "Docs/ResearchPortal"
SYSTEMS = ("22.04", "24.04", "26.04")
REFUSED = dict(directory=65, inside=65, unexpected=65, altered=1, recipe=1, index=1)
TOOLS = "1feca2901e7de2fe42d9a5c3e7f8c3d0006dd8723bbdb422a19cfcf38e44e507"


def require(ok, label):
    if not ok:
        raise ValueError(f"Inconsistent exercise record: {label}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def sha(file):
    return digest(file.read_bytes())


def command(folder, name, code=0):
    step = read(folder / (name+".json"))
    out = (folder / (name+".stdout")).read_bytes()
    err = (folder / (name+".stderr")).read_bytes()
    require(step["code"] == code and digest(out) == step["out"] and digest(err) == step["err"], name)
    require("--unshare-all" in step["cmd"] and "--clearenv" in step["cmd"], name)
    return out, err


def signal(path, ref):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    rows = [r.split() for r in data.decode("ascii").splitlines() if r.strip()]
    require(len(rows) == 24, path)
    for tick, row in enumerate(rows):
        index, time, level = map(Decimal, row)
        high = tick in (2, 3, 4, 10, 11, 12, 18, 19, 20)
        require(index == tick and abs(time-Decimal(tick)/1000) <= Decimal("1e-12")
                and level == (Decimal(str(ref["level"])) if high else 0), (path, tick))
    require(digest(data) == ref["signalSha256"], path)
    return digest(data)


def tools(path):
    require(sha(path) == TOOLS, path)
    with tarfile.open(path, "r:gz") as archive:
        actual = {}
        for member in archive:
            require(member.name.startswith("DeveloperTools/") or member.name == "DeveloperTools", member.name)
            if member.isdir():
                continue
            key = member.name[len("DeveloperTools/"):]
            require(member.isreg() and key not in actual and ".." not in Path(key).parts, key)
            actual[key] = digest(archive.extractfile(member).read())
        table = archive.extractfile("DeveloperTools/tools.sha256").read()
    wrapper = actual.pop("BuildDeveloper")
    listing = actual.pop("tools.sha256")
    require(table == "".join(f"{actual[k]}  {k}\n" for k in sorted(actual)).encode(), "internal list")
    source = (HERE / "BuildDeveloper.in").read_text(encoding="utf-8")
    require(digest(source.replace("@TOOLS@", listing).replace("@COUNT@", str(len(actual))).encode()) == wrapper,
            "BuildDeveloper")
    require(sha(HERE / "RunDeveloper") == actual["host/RunDeveloper"], "RunDeveloper")
    return dict(archive=TOOLS, bytes=path.stat().st_size, files=len(actual), catalog=listing,
                builder=wrapper, launcher=actual["host/RunDeveloper"], runtime=actual["host/runtime.sha256"])


def linux(root, version, refs, gui, expected, win):
    area = root / "linux01" / version
    steps = area / "logs"
    base = command(steps, "os")[0].decode()
    require(f'VERSION_ID="{version}"' in base, version)
    activation = json.loads(command(steps, "install")[0])
    require(activation["pin"] == expected["layout"] and activation["requested"] == "developer"
            and activation["installed"] == "designer,console,developer" and activation["files"] == 674
            and activation["downloadBytes"] == 0 and not activation["portal"], "selection")
    checked = json.loads(command(steps, "check")[0])
    require(checked["activation"] == activation["activation"] and
            checked == json.loads(command(steps, "after")[0]), "installed tree")
    removed = json.loads(command(steps, "remove")[0])
    require(not removed["retained"] and not removed["folderRemains"] and removed["removed"] == 675, "remove")
    command(steps, "reading03")
    shape = [0, 8, 0]
    for name, code in zip(("original03", "broken03", "restored03"), shape):
        out = command(steps, name, code)[0]
        require((b"different sample" if code else b"2720 signals of 97 samples") in out, name)
    exchange = area / "exchange01"
    cases = read(exchange / "final.json")
    require(cases["win-open"]["before"] == win["reopen"]["after"], "input from Windows")
    for case in ("own", "win"):
        result = cases[case+"-save"]["after"]
        require(result == cases[case+"-reopen"]["before"], "saved copy")
        for file, value in result.items():
            require(sha(exchange / (case+"-copy") / file) == value, file)
        out = b"".join(command(exchange, case+"-reject", 1))
        refusal = cases[case+"-reject"]
        require(b"Class 'NCoursePulse' does not exist in storage" in out
                and refusal["before"] == refusal["after"], "ordinary console")
        require(b"Configuration is VALID" in b"".join(command(exchange, case+"-check")), case)
    for key in ("own-save", "own-reopen", "win-open", "win-save", "win-reopen"):
        command(exchange, key)
        require(signal(exchange / (key+".txt"), refs["control"]) == cases[key]["signal"], key)
    variants = {}
    for mode in ("control", "half"):
        ref = refs[mode]
        command(steps, mode+"03")
        logs = area / ("run-"+mode+"02")
        build = read(logs / "build.json")
        tree = read(logs / "tree.json")
        require(tree == read(area / ("run-"+mode+"01") / "tree.json"), "GUI runtime bytes")
        require(sum(k.startswith("lib/") for k in tree) == 97 and "fonts.conf" in tree, "runtime")
        for program, binary in ref["binary"].items():
            record = build["targets"][program]
            require(record["binarySha256"] == tree[program] == binary and record["systemHeaders"] == 369
                    and record["singleFactory"], program)
        require(b"Verified 322 classes" in command(logs, "probe")[0], "registry")
        require(b"Configuration is VALID" in b"".join(command(logs, "inspect")), "component")
        for name in ("save", "reopen"):
            command(logs, name)
            signal(logs / (name+".txt"), ref)
        command(steps, "post-"+mode)
        signal(steps / ("post-"+mode+".txt"), ref)
        label = version+"-"+mode+"02"
        visible = gui["cases"][label]
        screen = root/"gui01/trial01/reports"/label
        require(visible["platform"] == "xcb" and visible["eventOrderVerified"] and visible["exit"] == 0
                and visible["visible"] and visible["elf"] == tree["NeuroModeler"]
                and visible["source"] == build["subjectSha256Lf"] and visible["projectUnchanged"], label)
        require(signal(screen / "Stimulus.Output.txt", ref) == visible["trace"], label)
        variants[mode] = dict(tree=sha(logs / "tree.json"), source=visible["source"], trace=visible["trace"],
                              report=sha(logs / "build.json"), display=visible["reportSha256"])
    return dict(system=version, activation=checked["activation"], files=checked["files"], ctest=shape,
                exchange=sha(exchange / "final.json"), variants=variants, removed=removed["removed"])


def check_lite_matrix(report, build, course):
    image = build["os"]["linux"]
    medium = image["media"]["Lite"]
    require(report["series"] == course["series"] == build["version"] and report["target"] == image["target"],
            "Linux release")
    require(report["layout"] == medium["layout"] and report["setup"] == medium["setup"]
            and report["wrapper"] == medium["start"], "Lite image")
    require(not report["externalSite"] and not report["officialRelease"] and not report["signatureVerified"]
            and report["client"] == "unmodified Lite" and report["protocol"] == "TLSv1.3", "local trial")
    require(report["tools"]["toolsSha256"] == course["tools"]["catalog"]
            and report["tools"]["buildDeveloper"] == course["tools"]["builder"]
            and report["tools"]["launcher"] == image["launcher"]["sha256"]
            and not report["tools"]["versionCode"] and not report["tools"]["toolCode"], "detached checks")
    tree = report["tree"]
    require(tree["choices"] == "10000000" and tree["files"] == 674 and tree["fileBytes"] == 419165589
            and report["downloadBytes"] == 419287263, "Developer choice")
    require(set(report["archives"]) == {f"payload/{k}.zip" for k in ("common", "console", "designer", "developer")},
            "Developer archives")
    require(len(report["matrix"]) == 3 and len({r["trustSha256"] for r in report["matrix"]}) == 3, "matrix")
    for pos, (row, full) in enumerate(zip(report["matrix"], course["linux"]), 1):
        require(row["name"] == f"run{pos:02d}" and f'Ubuntu {full["system"]}.' in row["base"]
                and full["activation"] == tree["activation"] and full["files"] == tree["files"], "match Full")
        require(row["removed"] and row["installerCases"] == 8 and row["additionalCases"] == 2, "step count")
        require(row["codes"] == {"01-no-trust": 69, "01b-unrelated-ca": 69, "02-wrong-address": 69,
                "03-developer": 0, "04-check": 0, "05-check-kit": 0, "06-console-version": 0,
                "07-recheck": 0, "08-remove": 0, "09-no-trust-again": 69}, row["name"])


def check_lite_logs(folder, report):
    for row in report["matrix"]:
        logs = folder/row["name"]/"logs"
        ledger = logs/"collection.sha256"
        require(sha(ledger) == row["rosterSha256"] and sha(logs/"summary.json") == row["summarySha256"], logs)
        rows = ledger.read_text(encoding="ascii").splitlines()
        require(len(rows) == row["logsMatched"], "log count")
        for record in rows:
            expected, name = record.split("  ")
            require(Path(name).name == name and sha(logs/name) == expected, name)
        data = read(logs/"summary.json")
        require(data["keysRemoved"] and data["interface"] == "lo" and not data["externalNetwork"], "isolation")
        for step in data["cases"]:
            label = step["label"]
            require(row["codes"][label] == step["code"] and step["reply"] == read(logs/(label+".stdout")), label)
            if step["code"] == 69:
                require(not step["requests"] and not step["verified"], label)
            elif step["operation"] == "remove":
                require(not step["reply"]["folderRemains"] and not step["reply"]["retained"], label)
            else:
                files = read(logs/(label+"-installed.json"))
                raw = json.dumps(files, ensure_ascii=False, sort_keys=True, separators=(",", ":"))+"\n"
                require(step["tree"] == report["tree"] and digest(raw.encode()) == step["tree"]["manifestSha256"]
                        and len(files) == 674 and sum(x["size"] for x in files.values()) == 419165589, label)
                if step["operation"] == "check":
                    require(not step["requests"] and not step["reply"]["downloadBytes"], label)
                else:
                    require(set(step["verified"]) == set(report["archives"])
                            and step["reply"]["requested"] == "developer"
                            and sum(r["written"] for r in step["requests"]) == report["downloadBytes"], label)
        detached = data["detached"].copy()
        detached.pop("bytesWithRuntime")
        require(detached == report["tools"], "tool checks")


def audit(root):
    build = read(DOCS/"InstalledLauncher.json")
    refs = read(DOCS/"DeliveryEvidence.json")["relink"]["Linux"]["variants"]
    gui = read(root/"gui01/summary.json")
    win = read(root/"win01/result.json")
    shape = read(root/"win01/shape.json")
    codes = [shape[k]["ctestExit"] for k in ("original", "incorrect", "restored")]
    require(codes == [0, 8, 0] and win["installedUnchanged"], "Windows shape")
    checks = root/"win01/logs"
    setup = read(checks/"01-install.out")
    require(setup["pin"] == build["os"]["windows"]["media"]["Full"]["layout"]
            and setup["files"] == 2612 and setup["activation"] == read(checks/"30-check.out")["activation"],
            "Windows setup")
    for name in ("13-save", "16-reopened"):
        signal(root/"win01"/name/"Stimulus.Output.txt", refs["control"])
    linux_rows = [linux(root, v, refs, gui, build["os"]["linux"]["media"]["Full"], win) for v in SYSTEMS]
    returned = read(root/"win02/result.json")
    check = read(root/"win02/verification.json")
    require(check["linuxSourceSha256"] == linux_rows[0]["exchange"], "return to Windows")
    for key in ("own", "win"):
        trial = returned["result"][key]
        require(trial["before"] == trial["after"] and trial["ordinary"]["exitCode"] == 1
                and trial["ordinary"]["unchanged"] and trial["developer"]["exitCode"] == 0, key)
        signal(root/"win02"/(key+"-run")/"Stimulus.Output.txt", refs["control"])
    for name, code in REFUSED.items():
        command(root/"linux01/24.04/refusals", name, code)
    return dict(series=build["version"], localTest=True, releaseAuthorized=False, humanObservations=0,
                tools=tools(root/"DeveloperTools.tar.gz"), linux=linux_rows, refusals=REFUSED,
                gui=sha(root/"gui01/summary.json"), windows=dict(files=setup["files"], ctest=codes,
                report=sha(root/"win01/result.json"), returned=sha(root/"win02/result.json"),
                xml=check["differences"], compilerPreinstalled=True, newClassRebuilt=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    result = audit(args.folder)
    require(result == read(DOCS/"DeveloperTools.json"), "published trial report")
    lite = read(DOCS/"DeveloperLite.json")
    check_lite_matrix(lite, read(DOCS/"InstalledLauncher.json"), result)
    check_lite_logs(args.folder/"lite01", lite)
    print("Developer tools, Full and Lite, six builds, GUI, console, removal and project exchange verified.")
