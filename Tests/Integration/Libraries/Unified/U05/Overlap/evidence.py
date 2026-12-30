"""Package U05.08 and verify every archived member on its host."""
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
series = Path('work/series08')
require(root.name == 'U05-08', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
prior = Path("../U05-07/work/series07")
verify("trace.sha256" if role == "native" else "../series07.sha256", prior)
require(sha(Path('protocol/Protocol.md')) == '42f9738b56ef967eac0c788b9cbe0a8d95ea8be4899afea7485160e737e88a59',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


trace = series/'trace.sha256' if role == 'native' else Path('work/series08.sha256')
verify(str(trace.resolve()), series)
lines = trace.read_bytes().splitlines(keepends=True)
codes = ("D","I12","I16","C12","C16","A12","A16","M12","M16","Q12","Q16")
expected = set()
models = set()
for code in codes:
    fields = ["design.txt","paths.tsv","threshold.tsv","trace.tsv","cold.tsv"]
    if code=="D":
        fields.extend(["growth.tsv","probes.tsv","reference.tsv"])
    else:
        fields.extend(["iterations.tsv","steps.tsv"])
        if code[0] in "AMQ":
            fields.append("signals.tsv")
    for i in range(1,21):
        key = f"{code}{i:02d}"
        models.add(key)
        expected.update(f"{key}/{name}" for name in fields)
require(len(lines) == len(expected) == 1680 and {r[66:].decode().strip() for r in lines} == expected,
        "incomplete traces")
print("data", len(lines), hashlib.sha256(b''.join(sorted(lines))).hexdigest())
controls = Path("work/part00.sha256")
for folder in (prior,series):
    verify(str(controls.resolve()),folder)
reused = {f"{code}{i:02d}" for code in codes[:5] for i in range(1,21)}
old = controls.read_bytes().splitlines(keepends=True)
require(len(old)==720 and len(reused)==100 and
        sorted(old)==sorted(line for line in lines if line[66:].decode().split("/")[0] in reused),
        "U05.07 control mismatch")
collect("pre.sha256","protocol/*","tools/*","logs/*.log",str(trace),str(controls))
if role == "native":
    verify(str(series / "inputs.sha256"))
    for name in ("logs/build01/exit","logs/build02/exit","work/series08/exit"):
        require(Path(name).read_text().strip()=="0",name)
    collect("work/series08/[DICAMQ]*/*","work/series08/*","work/series08/runtime/*","logs/build*/*")
    verify("synthetic.sha256","work/synthetic")
    collect("work/synthetic/*.log","work/synthetic/*.sha256","work/synthetic/*.tsv",
            "work/synthetic/runtime/*","src/Tests/Integration/Libraries/Unified/U05/Overlap/synthetic.cpp")
    for line in (series/"inputs.sha256").read_text().splitlines():
        p = line.split("  ",1)[1]
        if p.startswith("src/"):
            collect(p)
    for key in models-reused:
        folder = series/key
        require((folder/"exit").read_text().strip()=="0" and
                f"RELAY_PASS {key}" in (folder/"stdout.log").read_text().splitlines() and
                f"FIT_MATCH {key} " in (folder/"stdout.log").read_text(),key)
else:
    verify("logs/analysis.sha256")
    verify("logs/domain.sha256")
    verify("logs/channel.sha256")
    verify("synthetic.sha256","domain")
    collect("work/series08/*.json","work/series08/grid.npz","work/series08/grid-errors.tsv",
            "work/part??.sha256","logs/*.sha256","logs/*.utc","domain/*")
    def read(name):
        return json.loads((series/(name+".json")).read_text())
    for name in ("audit","verification","summary","steps","costs","crosscheck"):
        require(read(name)["ok"],name)
    audit = read("audit")
    require(not audit["partial"] and set(audit["models"])==models and
            audit["checked_trials"]==8360 and audit["cold_checked"]==220 and
            audit["legacy_subthreshold"]==3800 and audit["legacy_firing"]==5800, "audit")
    fit = read("verification")
    require((fit["reused_models"],fit["new_models"],fit["matched_files"])==(100,120,720) and
            set(read("maps")["matched_U05_07"])==reused and read("grid")["pairs"]==459*419 and
            len(read("growth")["models"])==20 and
            read("crosscheck")["matching_terminal_records"]==160,"series coverage")
    checked = json.loads(Path("domain/checked.json").read_text())
    vectors = json.loads(Path("domain/vectors.json").read_text())
    channel = json.loads(Path("domain/channel.json").read_text())
    profiles = json.loads(Path("domain/domain.json").read_text())["profiles"]
    require(checked["ok"] and checked["series"]==200 and
            checked["steps"]==read("steps")["totals"]["demonstrations"] and
            [profiles[k]["cases"] for k in ("12","16")]==[158801,158801] and
            vectors["ok"] and vectors["series"]==32472 and
            channel["ok"] and channel["intervals"]==820,"additional checks")
    for folder in Path("logs").glob("revision*"):
        if folder.is_dir():
            collect(str(folder)+"/*")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-08-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-08')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
