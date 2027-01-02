"""C++ readback controls. Generate synthetic fixtures in an empty test workspace. Never start the solver."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile
import time

from dispatch_integration import Session, command, read, require, sha
from iris_http import api
from iris_measure import HEADER, RESPONSES
from iris_protocol import ARCHIVE, FILES, PROFILE, PROFILE_SHA


def pack(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode("ascii")


def check(s, profile):
    s.start_manager()
    s.start_web()
    initial = api(s)
    require(initial["run"] is None and not initial["enabled"], "Test workspace is in use")
    cmd = command("irisStart", queue=initial["queue"], after="")
    key = cmd["command"]
    home = s.home / "iris2022"
    folder = home / key
    project = folder / "Iris2022"
    project.mkdir(parents=True)
    for name in FILES:
        shutil.copyfile(profile/name, project/name)
    job = dict(actor="browser", version=1, command=cmd, createdMs=str(int(time.time()*1000)),
               engineSha256=sha(s.console), inputs={k: sha(project/k) for k in FILES},
               profileSha256=PROFILE_SHA, seconds=1462)
    (folder/"request.json").write_bytes(pack(job))
    digest = sha256(pack(job)).hexdigest()
    (home/"latest.json").write_bytes(pack(dict(id=key, requestSha256=digest)))
    (folder/"started.json").write_bytes(pack(dict(requestSha256=digest)))
    rows = read(ARCHIVE)["authorRecords"]
    files = {}

    def record(row):
        values = "\t".join(map(str, row["D"]+row["S"]))+"\t"
        return ("\n".join([HEADER, values, RESPONSES, *row["bits"]])+"\n").encode("utf-8")

    def snapshot():
        state = api(s)["run"]
        require(state["id"] == key and state["profileSha256"] == PROFILE_SHA, "Unexpected job identity")
        return state

    def incomplete(count, partial):
        row = snapshot()
        require(row["state"] == "running" and row["stages"] == rows[:count] and row["partial"] == partial and
                row["receiptSha256"] is None, "Partial records were counted as complete")

    incomplete(0, 0)
    started = folder / "started.json"
    saved = started.read_bytes()
    started.write_bytes(pack(dict(requestSha256="0"*64)))
    try:
        require(api(s, expected=409)["error"] == "iris_storage", "Wrong active start record")
    finally:
        started.write_bytes(saved)
    incomplete(0, 0)
    for n, row in enumerate(rows, 1):
        output = project / f"output_data{n}.txt"
        data = record(row)
        output.write_bytes(data[:-1])
        incomplete(n-1, 149)
        with output.open("ab") as stream:
            stream.write(b"\n")
        incomplete(n, 0)
        files[output.name] = sha(output)

    receipt = folder / "receipt.json"
    result = dict(version=1, state="completed", id=key, requestSha256=digest, partial=0, files=files, stages=rows)
    receipt.write_bytes(pack(result))
    baseline = snapshot()
    require(baseline["state"] == "completed" and baseline["stages"] == rows and
            baseline["receiptSha256"] == sha(receipt), "Valid readback refused")
    rejected = []

    def damaged(name, file, new):
        old = file.read_bytes()
        require(old != new, f"Empty mutation {name}")
        file.write_bytes(new)
        try:
            require(api(s, expected=409)["error"] == "iris_storage", f"Accepted mutation {name}")
            rejected.append(name)
        finally:
            file.write_bytes(old)
        require(snapshot() == baseline, f"Cannot restore {name}")

    damaged("startParent", started, pack(dict(requestSha256="0"*64)))
    damaged("startEmpty", started, b"")
    damaged("startExtra", started, pack(dict(requestSha256=digest, extra=True)))
    started.unlink()
    try:
        require(api(s, expected=409)["error"] == "iris_storage", "Accepted missing start record")
        rejected.append("startMissing")
    finally:
        started.write_bytes(saved)
    require(snapshot() == baseline, "Cannot restore start record")

    corrupt = project / "output_data4.txt"
    original = corrupt.read_bytes()
    split = original.splitlines(keepends=True)
    damaged("truncated", corrupt, original[:-1])
    damaged("extra", corrupt, original + b"0\n")
    damaged("header", corrupt, b"X" + original[1:])
    damaged("invalidAnswer", corrupt, original[:-2]+b"2\n")
    index = 3+50
    changed = split.copy()
    changed[index] = b"0\n" if changed[index] == b"1\n" else b"1\n"
    damaged("answer51", corrupt, b"".join(changed))
    a, b = (split.index(bit, 3+50, 3+100) for bit in (b"0\n", b"1\n"))
    split[a], split[b] = split[b], split[a]
    damaged("sameTotal", corrupt, b"".join(split))
    for k in ("D", "S"):
        altered = dict(rows[3], **{k: rows[3][k].copy()})
        altered[k][0] += 1
        damaged(k, corrupt, record(altered))
    for name in ("Model_00.xml", "Parameters_00.xml"):
        file = project / name
        damaged(name, file, file.read_bytes().replace(b">2</HistoricalCompatibility>", b">1</HistoricalCompatibility>"))
    damaged("receiptStage", receipt, pack(dict(result, stages=rows[:-1])))
    damaged("receiptFile", receipt, pack(dict(result, files=dict(files, **{corrupt.name: "a"*64}))))
    damaged("receiptParent", receipt, pack(dict(result, requestSha256="b"*64)))
    damaged("request", folder/"request.json", pack(dict(job, seconds=1461)))
    damaged("anchor", home/"latest.json", pack(dict(id=key, requestSha256="c"*64)))
    require(not (folder/"console.log").exists() and not (folder/"supervisor.lock").exists(), "Unexpected solver")
    return dict(status="passed", synthetic=True, starts=0, partialSnapshots=30, rejected=["activeStartParent", *rejected],
                dispatcher=sha(s.dispatcher), portal=sha(s.portal))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "project"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=PROFILE)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="nm-readback-") as tmp:
        base = Path(tmp).resolve()
        session = Session(base, args.portal.resolve(), args.dispatcher.resolve(),
                          args.console.resolve(), args.project.resolve())
        try:
            report = check(session, args.profile.resolve())
        finally:
            session.close()
    if args.out:
        with args.out.open("x", encoding="utf-8") as file:
            file.write(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report))
