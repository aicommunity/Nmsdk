"""Coordinate two accept_network.py workers on preselected hosts via trusted private pipes."""
import json
from queue import Queue, Empty
import re
from threading import Thread
from uuid import UUID

from layout import digest, document, require, sha


# Independent pins for the LF snapshot at CSNM.Ns=2. The controller has no access to either project folder.
NESTED_SHA256 = "c9f38e8f753610f26d94f91ebc3dbfc077f1657da7925a3d51e47d0d45519f62"
# Keep RunFiles.cpp input order for inputs.json (version 4).
NESTED_FILES = {
    "View/Interface.xml": (6306, "02c12ba466c76c0cd91cd1e73074b1ffeaa3ae9f6b7b4204feda852d5a3daeb2"),
    "Data/Model_00.xml": (5415, "b16b47d1df3022e8ab209354519a6ecc08c8e2867c2fe6fb0bf13223b3d2eec4"),
    "Data/Parameters_00.xml": (4682, "791a52521fc1dfb3c0ccf70baaf0da9a33f4ecff14aa6c37f2922fbf6b335338"),
    "README.md": (6635, "83187fc1ef983dbef507c9e434c7792755f4f55c69dde6aae4625a4b22495213"),
    "project.ini": (1774, "45b99835bf22de902804d452d47bd6cd689f404959f60f8654aff3a825090fe8"),
}


def validate_nested(user, site):
    files = site["files"]
    require(user.get("received")=={name:h for name,(_,h) in NESTED_FILES.items()}, "Unexpected nested Fig5 inputs")
    source = dict(layout="nested", ns=2, amplitude=1, revision=user["id"],
                  projectSha256=user["project"], profileSha256=user["profile"])
    inputs = dict(version=4, source=source,
                  files=[dict(path=k, bytes=n, sha256=h) for k,(n,h) in NESTED_FILES.items()])
    command = dict(action="submit", experiment="project:variant:Fig5Segments", command=user["command"],
                   ns=2, paused=True, parentOwner="", parentRun="", parentReceiptSha256="", filesSha256=NESTED_SHA256)
    origin = dict(version=1, id=user["id"], requestSha256=files["request.json"], submission=command)
    # Qt Compact records omit the final LF used in packaging documents.
    require(all(digest(document(data).rstrip(b"\n"))==files[key] for key,data in
                (("inputs.json",inputs), ("submission.json",origin))), "Unrelated Fig5 manifest or command")
    record = user.get("calculation")
    require(isinstance(record, dict) and record.get("rows")==3200 and record.get("columns")==9
            and record.get("trace")==site["trace"] and record.get("unchanged") is True, "Missing returned calculation")
    errors = record.get("errors")
    require(isinstance(errors, list) and len(errors)==9 and
            all(type(v) in (int, float) and v==0 for v in [*errors, record.get("maxError")]),
            "Returned calculation differs from the server")
    outputs = record.get("outputs")
    require(isinstance(outputs, dict) and set(outputs)=={"CSNM.Output.txt","IaF.Output.txt","PGenerator.Output.txt"}
            and all(sha(pin) for pin in outputs.values()), "Missing console output digests")


def read_frame(process, step, timeout=450):
    lines = Queue()
    Thread(target=lambda: lines.put(process.stdout.readline(32769)), daemon=True).start()
    try:
        raw = lines.get(timeout=timeout)
    except Empty as exc:
        raise ValueError("Worker timeout at " + step) from exc
    require(raw.endswith(b"\n") and len(raw)<=32768 and b"PRIVATE KEY" not in raw,
            "Missing or unexpected worker output at " + step)
    frame = json.loads(raw)
    require(frame["step"]==step, "Unexpected step, expected "+step)
    return frame


def validate(info, reports, *, build_only=False, transfer=False, nested=False):
    require(set(info)==set(reports)=={"client", "serve"}, "Role mismatch")
    left, right = info["client"], info["serve"]
    user, site = reports["client"], reports["serve"]
    scope = "build-test" if build_only else "local-test"
    require(left["version"]==right["version"] and left["scope"]==right["scope"]==scope,
            "Different versions or trial scope")
    require(left["project"]==right["project"]==user["project"], "Different Fig5 projects")
    for item in (left, right):
        require(item["files"]>0 and set(item["binaries"])=={"console","dispatcher","compute","portal"},
                "Missing program")
        if build_only:
            reviewed = dict(binaries=item["binaries"], project=item["project"])
            require(item["files"] == 9 and digest(document(reviewed)) == item["inputsSha256"],
                    "Changed build or project")
        pins = ("inputsSha256",) if build_only else ("layoutSha256", "archive", "setupSha256")
        for value in (item["project"], *(item[key] for key in pins), *item["binaries"].values()):
            require(sha(value), "Missing program or package digest")
    local = user["repeat"]
    require(user["serverEngine"]==right["binaries"]["console"] and
            local["engine"]==left["binaries"]["console"], "Wrong execution platform")
    require(user["id"]==site["id"]!=local["id"] and user["receipt"]==site["files"]["receipt.json"]
            and local["receipt"]!=user["receipt"], "Wrong job or receipt")
    require(all(re.fullmatch(r"[1-9][0-9]{0,19}", x) for x in (user["id"],local["id"])), "Invalid run id")
    require(user["workspace"]==site["workspace"]!=local["workspace"], "Local queue reused")
    identifiers = [UUID(v) for v in (site["workspace"], local["workspace"], user["command"], user["resume"])]
    require(len(set(identifiers))==4 and all(v.int for v in identifiers), "Reused identifier")
    require(site["workerPreserved"] is True and site["submissionPreserved"] is True
            and user["unavailable"] is True and user["commandsReused"] is True, "Missing recovery proof")
    names = NESTED_FILES if nested else ("Interface.xml","Model_00.xml","Parameters_00.xml","README.md","project.ini")
    require(set(site["files"])=={"request.json", "receipt.json", "inputs.json", "submission.json",
             *("snapshot/"+n for n in names)},
            "Incomplete server record")
    for pin in (site["marker"], site["lock"], user["profile"], local["receipt"], *site["files"].values()):
        require(sha(pin), "Invalid result digest")
    if nested:
        validate_nested(user, site)
    else:
        require("calculation" not in user, "Unexpected nested calculation")
    if transfer or nested:
        expected = NESTED_SHA256 if nested else "0d11e78547d488bdfdd90018edf4da903fc3224a77911a32f45fd471b6648c9f"
        require(user.get("checked") is True and user.get("filesSha256")==site.get("filesSha256")==expected,
                "Unverified returned project")
        require({"snapshot/"+name:value for name,value in user["received"].items()} ==
                {k:v for k,v in site["files"].items() if k.startswith("snapshot/")},
                "Different project after return")
    else:
        require("filesSha256" not in user and "filesSha256" not in site, "Unexpected transfer mode")
    require(user["ticks"]==3200 and user["columns"]==9 and
            site["trace"]==user["trace"]==user["local"]==local["trace"]==
            "4ae0aae86e4acb5244ce8b69def03608ef7f4659ab8bf3238ac1b9574b0a5f4e", "Fig5 result mismatch")


def coordinate(server, client, *, build_only=False, transfer=False, nested=False):
    """The caller starts both workers with binary pipes and collects stderr separately."""
    roles = {"serve":server, "client":client}
    try:
        info = {}
        for role, proc in roles.items():
            first = read_frame(proc, "installed")
            require(first["role"]==role, "Unexpected test role")
            info[role] = first["info"]
        require(info["serve"]["project"]==info["client"]["project"] and
                info["serve"]["version"]==info["client"]["version"], "Mixed test pair")
        for i, step in enumerate(("request", "ready", "paused", "offline", "disconnected", "resume", "completed")):
            source, dest = (server, client) if i % 2 else (client, server)
            frame = read_frame(source, step)
            dest.stdin.write(json.dumps(frame, separators=(",",":")).encode()+b"\n")
            dest.stdin.flush()
        reports = {}
        for role, proc in roles.items():
            done = read_frame(proc, "done")
            require(done["role"]==role and done["released"] is True and proc.wait(timeout=45)==0,
                    "Worker cleanup failed")
            reports[role] = done["report"]
        validate(info, reports, build_only=build_only, transfer=transfer, nested=nested)
        return dict(info=info, reports=reports, cleanSystem=False, releaseAuthorized=False)
    finally:
        for proc in roles.values():
            if not proc.stdin.closed:
                proc.stdin.close()
        for proc in roles.values():
            proc.wait(timeout=240)
