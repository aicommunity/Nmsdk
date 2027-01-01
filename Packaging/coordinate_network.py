"""Coordinate two accept_network.py workers on preselected hosts via trusted private pipes."""
import json
from queue import Queue, Empty
import re
from threading import Thread
from uuid import UUID

from layout import digest, document, require, sha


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


def validate(info, reports, *, build_only=False, transfer=False):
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
    require(set(site["files"])=={"request.json", "receipt.json", "inputs.json", "submission.json",
             *("snapshot/"+n for n in ("Interface.xml","Model_00.xml","Parameters_00.xml","README.md","project.ini"))},
            "Incomplete server record")
    for pin in (site["marker"], site["lock"], user["profile"], local["receipt"], *site["files"].values()):
        require(sha(pin), "Invalid result digest")
    if transfer:
        require(user["checked"] is True and user["filesSha256"]==site["filesSha256"]==
                "0d11e78547d488bdfdd90018edf4da903fc3224a77911a32f45fd471b6648c9f",
                "Unverified returned project")
        require({"snapshot/"+name:value for name,value in user["received"].items()} ==
                {k:v for k,v in site["files"].items() if k.startswith("snapshot/")},
                "Different project after return")
    else:
        require("filesSha256" not in user and "filesSha256" not in site, "Unexpected transfer mode")
    require(user["ticks"]==3200 and user["columns"]==9 and
            site["trace"]==user["trace"]==user["local"]==local["trace"]==
            "4ae0aae86e4acb5244ce8b69def03608ef7f4659ab8bf3238ac1b9574b0a5f4e", "Fig5 result mismatch")


def coordinate(server, client, *, build_only=False, transfer=False):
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
        validate(info, reports, build_only=build_only, transfer=transfer)
        return dict(info=info, reports=reports, cleanSystem=False, releaseAuthorized=False)
    finally:
        for proc in roles.values():
            if not proc.stdin.closed:
                proc.stdin.close()
        for proc in roles.values():
            proc.wait(timeout=240)
