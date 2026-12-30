"""Package U05.09 and verify every archived member on its host."""
from pathlib import Path
import hashlib
import io
import json
import socket
import subprocess
import tarfile


def sha(path):
    with path.open('rb') as f:
        return digest(f)


def digest(f):
    h = hashlib.sha256()
    for b in iter(lambda: f.read(1024*1024), b''):
        h.update(b)
    return h.hexdigest()


def verify(path, cwd='.'):
    subprocess.run(['sha256sum', '--quiet', '-c', path], cwd=cwd, check=True)


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


root = Path.cwd()
role = {'M40': 'native', 'user-X99': 'comparison'}[socket.gethostname()]
series = Path('work/series09')
require(root.name == 'U05-09', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
prior = Path("../U05-08/work/series08")
verify("trace.sha256" if role == "native" else "../series08.sha256", prior)
require(sha(Path('protocol/Protocol.md')) == '7770f295522edb7b2c8c06436004173ee80499cba6977bcb80246b1af2e78024',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


trace = series/'trace.sha256' if role == 'native' else Path('work/series09.sha256')
verify(str(trace.resolve()), series)
lines = trace.read_bytes().splitlines(keepends=True)
codes = ("D","Q12","Q16","W12","W16")
expected = set()
models = set()
for code in codes:
    fields = ["design.txt","paths.tsv","threshold.tsv","trace.tsv","cold.tsv"]
    if code=="D":
        fields.extend(["growth.tsv","probes.tsv","reference.tsv"])
    else:
        fields.extend(["iterations.tsv","steps.tsv"])
        fields.append("signals.tsv")
        if code[0] == "W":
            fields.append("memory.tsv")
    for i in range(1,29):
        key = f"{code}{i:02d}"
        models.add(key)
        expected.update(f"{key}/{name}" for name in fields)
require(len(lines) == len(expected) == 1176 and {r[66:].decode().strip() for r in lines} == expected,
        "incomplete traces")
print("data", len(lines), hashlib.sha256(b''.join(sorted(lines))).hexdigest())
controls = Path("work/part00.sha256")
for folder in (prior,series):
    verify(str(controls.resolve()),folder)
reused = {f"{code}{i:02d}" for code in codes[:3] for i in range(1,21)}
old = controls.read_bytes().splitlines(keepends=True)
require(len(old)==480 and len(reused)==60 and
        sorted(old)==sorted(line for line in lines if line[66:].decode().split("/")[0] in reused),
        "U05.08 control mismatch")
collect("pre.sha256","protocol/*","tools/*","logs/*.log",str(trace),str(controls))
if role == "native":
    verify(str(series / "inputs.sha256"))
    for name in ("logs/build01/exit","logs/build02/exit","work/series09/exit"):
        require(Path(name).read_text().strip()=="0",name)
    collect("work/series09/[DQW]*/*","work/series09/*","work/series09/runtime/*","logs/build*/*")
    verify("logs/control.sha256")
    collect("logs/control.sha256","src/Libraries/Nmsdk-PulseLib/Core/NGuardedIntervalRelayLearner.h")
    verify("synthetic.sha256","work/synthetic")
    collect("work/synthetic/*.log","work/synthetic/*.sha256","work/synthetic/*.tsv",
            "work/synthetic/runtime/*","src/Tests/Integration/Libraries/Unified/U05/Memory/synthetic.cpp")
    for line in (series/"inputs.sha256").read_text().splitlines():
        p = line.split("  ",1)[1]
        if p.startswith("src/"):
            collect(p)
    for key in models-reused:
        folder = series/key
        require((folder/"exit").read_text().strip()=="0" and
                f"RELAY_PASS {key}" in (folder/"stdout.log").read_text().splitlines() and
                (key.startswith("D") or f"FIT_MATCH {key} " in (folder/"stdout.log").read_text()),key)
else:
    verify("logs/analysis.sha256")
    verify("logs/domain.sha256")
    verify("synthetic.sha256","domain")
    collect("work/series09/*.json","work/series09/grid.npz","work/series09/grid-errors.tsv",
            "work/part??.sha256","logs/*.sha256","logs/*.utc","domain/*")
    def read(name):
        return json.loads((series/(name+".json")).read_text())
    for name in ("audit","verification","summary","steps","exchange","crosscheck"):
        require(read(name)["ok"],name)
    audit = read("audit")
    require(not audit["partial"] and set(audit["models"])==models and
            audit["checked_trials"]==5320 and audit["cold_checked"]==140 and
            audit["legacy_subthreshold"]==2280 and audit["legacy_firing"]==3480, "audit")
    fit = read("verification")
    require((fit["reused_models"],fit["new_models"],fit["matched_files"])==(60,80,480) and
            set(read("maps")["matched_U05_08"])==reused and read("grid")["pairs"]==459*419 and
            len(read("growth")["models"])==28 and
            read("crosscheck")["matching_terminal_records"]==56,"series coverage")
    checked = json.loads(Path("domain/checked.json").read_text())
    stress = json.loads(Path("domain/stress.json").read_text())
    profiles = json.loads(Path("domain/domain.json").read_text())["profiles"]
    require(checked["ok"] and checked["series"]==56 and
            checked["steps"]==read("steps")["totals"]["memory_checked"] and
            [profiles[k]["cases"] for k in ("12","16")]==[158801,158801] and
            stress["ok"] and stress["series"]==140 and
            stress["controls"]["W"]["t"]==checked["steps"],"additional checks")
    calibration = json.loads(Path("protocol/calibration.json").read_text())
    require(sha(Path("tools/calibrate.py"))==calibration["script"], "calibration script")
    for row in calibration["scans"].values():
        require(sha(Path(row["source"]))==row["sha256"], "scan")
    for folder in Path("logs").glob("revision*"):
        if folder.is_dir():
            collect(str(folder)+"/*")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-09-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-09')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
