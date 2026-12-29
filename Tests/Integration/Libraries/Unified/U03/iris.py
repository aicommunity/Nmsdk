"""M40, from the isolated U03 root: tools/iris.py prepare | run RUNID EXE."""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import time


ROOT = Path.cwd()
WORK = ROOT / "work"
INPUT = WORK / "iris.txt"
U02 = ROOT.parent / "U02"
PATTERNS = U02 / "frozen/patterns.csv"
EXPECTED = U02 / "frozen/expected.csv"
FRONTS = U02 / "summary/fronts01/fronts.csv"
KEYS = set("22 37 45 51 60 61 64 84 90 111 129 134 mean".split())
GROUPS = 8
TIMEOUT = 21600


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def inputs():
    delays = {}
    for r in rows(PATTERNS):
        key = r["key"]
        if key in KEYS:
            values = [r[f"x{i}"] for i in range(1, 6)]
            require(key not in delays and all(0 <= float(x) <= .2 for x in values), key)
            delays[key] = values  # Preserve the original decimal representations.
    require(delays.keys() == KEYS, "incomplete Iris panel")

    fronts = {}
    for r in rows(FRONTS):
        if r["key"] not in KEYS:
            continue
        edge = r["key"], int(r["mode"]), int(r["line"])
        tick = int(r["source"])
        require(edge not in fronts and edge[1] in (0, 2) and 1 <= edge[2] <= 5, edge)
        require(tick == int(r["grid"]) and 0 <= tick < 640, edge)
        fronts[edge] = tick
    require(len(fronts) == len(KEYS) * 2 * 5, "incomplete measured fronts")

    records, counts, seen = [], [], set()
    for r in rows(EXPECTED):
        if r["set"] not in ("cold0", "cold1", "cold2"):
            continue
        key, mode = r["key"], int(r["order"])
        require(key in KEYS and (key, mode) not in seen and r["set"] == f"cold{mode}", r)
        seen.add((key, mode))
        require(r["step"] == "mixed" and r["refined"] == r["discrete"] == "0", r)
        require(r["D0"].split() == r["S0"].split() == ["1"] * 5, r)
        d, s = r["D"].split(), r["S"].split()
        require(len(d) == len(s) == 5 and all(int(v) >= 1 for v in d + s), r)
        n = int(r["N"])
        require(0 < n <= 150 and math.isfinite(float(r["deviation"])), r)
        # Only mode 2 rounds input delays. Use observed source ticks, never raw.
        ticks = [fronts[key, 2 if mode == 2 else 0, j] for j in range(1, 6)]
        fields = [len(records), key, mode, *delays[key], *ticks, *d, *s, n, r["deviation"]]
        records.append(" ".join(map(str, fields)) + "\n")
        counts.append(n)
    require(len(records) == 39, "expected 13 patterns in each of three cold modes")
    return "".join(records).encode("ascii"), counts


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def shard(folder, exe, counts, group):
    sub = folder / f"shard{group:02d}"
    sub.mkdir()
    capture = sub / "capture"
    capture.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GTEST_")}
    env.update(QT_QPA_PLATFORM="offscreen", TIMELEARNER_EXECUTION_OUTPUT=str(capture),
               OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               TMPDIR=str(sub), LC_ALL="C.UTF-8")
    cmd = [str(exe), "iris", str(INPUT), str(group), str(GROUPS)]
    expected = [(i, counts[i]) for i in range(group, len(counts), GROUPS)]
    started = time.time()
    save(sub / "start.json", dict(command=cmd, start=started, expected=expected))
    errors, passed = [], []
    with (sub / "run.log").open("xb") as out, (sub / "stderr.log").open("xb") as err:
        try:
            code = subprocess.run(cmd, cwd=sub, env=env, stdout=out, stderr=err,
                                  stdin=subprocess.DEVNULL, timeout=TIMEOUT).returncode
        except subprocess.TimeoutExpired as exc:
            code = 124
            errors.append(str(exc))
        except OSError as exc:
            code = 127
            errors.append(str(exc))
    (sub / "exit").write_text(f"{code}\n")
    with (sub / "run.log").open("rb") as stream:
        for line in stream:
            if b"U03_PASS" in line:
                match = re.fullmatch(rb"U03_PASS\s+([0-9]+)\s+([0-9]+)", line.strip())
                if match:
                    passed.append(tuple(map(int, match.groups())))
                else:
                    errors.append(f"malformed result {line[:160]!r}")
    if sorted(passed) != expected:
        errors.append("missing, duplicate, misplaced or incorrect (index, N)")
    status = dict(group=group, exit=code, seconds=time.time() - started, expected=expected,
                  observed=passed, errors=errors, ok=code == 0 and not errors)
    save(sub / "status.json", status)
    print(sub.name, code, len(passed), status["ok"], flush=True)
    return status


def run(runid, executable, data, counts):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", runid), "invalid run ID")
    exe = Path(executable).resolve(strict=True)
    require(exe.is_file() and os.access(exe, os.X_OK), "expected an executable")
    require(not WORK.resolve().is_relative_to(exe.parent), "work must lie outside runtime")
    require(INPUT.read_bytes() == data, "work/iris.txt differs from U02")
    require(shutil.disk_usage(WORK).free > 50 * 1024**3, "less than 50 GiB free")
    folder = WORK / runid
    folder.mkdir()  # Never reuse a previous run.
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    limit = 512 * 1024**2
    if soft == resource.RLIM_INFINITY or soft > limit:
        resource.setrlimit(resource.RLIMIT_FSIZE, (limit, hard))
    os.nice(8)
    files = [Path(__file__).resolve(), PATTERNS, EXPECTED, FRONTS, INPUT, exe]
    ini = exe.with_name("NeuroModelerConsole.ini")
    if ini.is_file():
        files.append(ini)
    hashes = {str(f): sha(f) for f in files}
    started = time.time()
    save(folder / "start.json", dict(start=started, sha256=hashes, timeout=TIMEOUT))
    with ThreadPoolExecutor(max_workers=GROUPS) as pool:
        jobs = [pool.submit(shard, folder, exe, counts, i) for i in range(GROUPS)]
        statuses = []
        for i, job in enumerate(jobs):
            try:
                statuses.append(job.result())
            except Exception as exc:
                statuses.append(dict(group=i, ok=False, errors=[repr(exc)], observed=[]))
    observed = sorted(pair for s in statuses for pair in s["observed"])
    changed = [name for name, old in hashes.items() if not Path(name).is_file() or sha(Path(name)) != old]
    ok = not changed and all(s["ok"] for s in statuses) and observed == list(enumerate(counts))
    report = dict(ok=ok, run=runid, host=os.uname().nodename, start=started, end=time.time(),
                  sha256=hashes, changed=changed, expected=len(counts), observed=len(observed),
                  shards=statuses)
    save(folder / "report.json", report)
    print(folder / "report.json", "ok" if ok else "failed", flush=True)
    return int(not ok)


def main(args):
    require(sys.platform == "linux" and os.uname().nodename == "M40", "run only on M40")
    if args == ["prepare"]:
        data, counts = inputs()
        WORK.mkdir(exist_ok=True)
        with INPUT.open("xb") as stream:
            stream.write(data)
        print(INPUT, len(counts), sha(INPUT))
        return 0
    if len(args) == 3 and args[0] == "run":
        return run(args[1], args[2], *inputs())
    raise SystemExit("usage: python3 tools/iris.py prepare | run RUNID EXE")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
