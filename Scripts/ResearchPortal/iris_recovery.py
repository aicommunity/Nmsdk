"""Verify interrupted Iris publication from synthetic on-disk states. Never start a solver."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import time

from dispatch_integration import Session, command, read, require, sha, stop
from iris_http import api
from iris_protocol import FILES, PROFILE, PROFILE_SHA
from iris_readback import pack


def check(session):
    s = session
    s.start_manager()
    s.start_web()
    initial = api(s)
    require(initial["run"] is None and not initial["enabled"], "Private disabled workspace required")
    root = s.home/"iris2022"
    root.mkdir()
    locator = root/"latest.json"
    outcomes = []
    after = ""
    for index, state in enumerate(("beforeMove", "afterMove", "afterFailure"), 1):
        message = command("irisStart", after=after, queue=initial["queue"])
        key = message["command"]
        name = f".iris-prepare-test{index:02}"
        original, final = s.home/name, root/key
        folder = original if state == "beforeMove" else final
        project = folder/"Iris2022"
        project.mkdir(parents=True)
        for file in FILES:
            shutil.copyfile(PROFILE/file, project/file)
        inputs = {n: sha(project/n) for n in FILES}
        job = dict(actor="browser", version=1, command=message, createdMs=str(int(time.time()*1000)),
                   engineSha256=sha(s.console), inputs=inputs, profileSha256=PROFILE_SHA, seconds=1462)
        (folder/"request.json").write_bytes(pack(job))
        digest = sha(folder/"request.json")
        handle = dict(id=key, requestSha256=digest)
        pending = dict(handle, preparing=name)
        failed = dict(handle, version=1, files={}, partial=0, stages=[], state="failed")
        stop(s.manager)
        if state == "afterFailure":
            (folder/"receipt.json").write_bytes(pack(failed))
        locator.write_bytes(pack(pending))
        s.start_manager()
        for bad in (dict(pending, preparing="../other"), dict(pending, requestSha256="a"*64),
                    dict(pending, extra=True)):
            locator.write_bytes(pack(bad))
            require(api(s, expected=409)["error"] == "iris_storage", "Corrupt pending anchor accepted")
            require(locator.read_bytes() == pack(bad) and folder.is_dir(), "Bad anchor changed files")
        locator.write_bytes(pack(pending))
        file = project/"Parameters_00.xml"
        data = file.read_bytes()
        file.write_bytes(data+b" ")
        require(api(s, expected=409)["error"] == "iris_storage" and folder.is_dir(), "Wrong inputs accepted")
        file.write_bytes(data)
        before = api(s)
        require(before["run"]["id"] == key and before["run"]["state"] == "failed" and
                before["run"]["receiptSha256"] is None and not before["run"]["stages"], "False completion")
        require(api(s, message) == dict(ok=True, id=key, queue=initial["queue"]) and api(s) == before,
                "Same command changed interrupted run")
        require(not original.exists() and read(locator) == handle and read(final/"receipt.json") == failed and
                sha(final/"request.json") == digest, "Recovery did not preserve the request")
        require({p.name for p in final.iterdir()} == {"Iris2022", "request.json", "receipt.json"} and
                {p.name: sha(p) for p in (final/"Iris2022").iterdir()} == inputs, "Unexpected launch or change")
        outcomes.append(dict(interruption=state, id=key, requestSha256=digest, state="failed"))
        after = key
    return dict(status="passed", starts=0, synthetic=True, recovered=outcomes, rejected=12,
                dispatcher=sha(s.dispatcher), portal=sha(s.portal))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "project"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="nm-publish-") as tmp:
        session = Session(Path(tmp).resolve(), args.portal.resolve(), args.dispatcher.resolve(),
                          args.console.resolve(), args.project.resolve())
        try:
            result = check(session)
        finally:
            session.close()
    if args.out:
        with args.out.open("x", encoding="utf-8") as file:
            print(json.dumps(result, indent=2), file=file)
    print(json.dumps(result))
