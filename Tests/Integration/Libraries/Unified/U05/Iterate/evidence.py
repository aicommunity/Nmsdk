"""Package U05.06 and verify every archived member on its host."""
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
series = Path('work/series06')
require(root.name == 'U05-06', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
prior = Path("../U05-05/work/series05")
verify("trace.sha256" if role == "native" else "../series05.sha256", prior)
require(sha(Path('protocol/Protocol.md')) == 'f55b3f40f7c1eb45021fb1236ca99d2629a609bb480e3daaf6714bb200904576',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


trace = series/'trace.sha256' if role == 'native' else Path('work/series06.sha256')
verify(str(trace.resolve()), series)
lines = trace.read_bytes().splitlines(keepends=True)
codes = ("D","R12","R16","I12","I16","P12","P16")
expected = {"pairs/pairs.tsv"}
models = []
for code in codes:
    fields = ["design.txt","paths.tsv","threshold.tsv","trace.tsv","cold.tsv"]
    if code=="D":
        fields.extend(["growth.tsv","probes.tsv","reference.tsv"])
    elif code.startswith("R"):
        fields.extend(["alignment.tsv","adapt.tsv"])
    else:
        fields.extend(["iterations.tsv","steps.tsv"])
    for i in range(1,13):
        key = f"{code}{i:02d}"
        models.append(key)
        expected.update(f"{key}/{name}" for name in fields)
require(len(lines) == len(expected) == 601 and {r[66:].decode().strip() for r in lines} == expected,
        "incomplete traces")
print("data", len(lines), hashlib.sha256(b''.join(sorted(lines))).hexdigest())
for code in ("D","R12","R16"):
    for i in range(1,5):
        for name in ("design.txt","paths.tsv","threshold.tsv"):
            require(sha(prior/f"{code}{i+8:02d}"/name)==sha(series/f"{code}{i:02d}"/name),
                    "U05.05 control changed")
for i in range(1,5):
    for name in ("growth.tsv","probes.tsv"):
        require(sha(prior/f"D{i+8:02d}"/name)==sha(series/f"D{i:02d}"/name),
                "U05.05 direct growth changed")
verify("replay.sha256","work/replay")
print("replay",sha(Path("work/replay/replay.sha256")))
collect("pre.sha256","protocol/*","tools/*","logs/*.log",str(trace),"work/replay/replay.sha256")
if role == "native":
    verify(str(series / "inputs.sha256"))
    for name in ("logs/build01/exit","logs/build02/exit","work/series06/exit"):
        require(Path(name).read_text().strip()=="0",name)
    collect("work/series06/[DIRP]*/*","work/series06/pairs/*","work/series06/*",
            "work/series06/runtime/*","logs/build*/*","work/replay/[DI]*/*.log",
            "work/replay/[DI]*/replay.tsv","work/replay/runtime/*","work/replay/*.utc",
            "src/Tests/Integration/Libraries/Unified/U05/Iterate/replay.cpp")
    for line in (series/"inputs.sha256").read_text().splitlines():
        p = line.split("  ",1)[1]
        if p.startswith("src/"):
            collect(p)
    for key in models+["pairs"]:
        folder = series/key
        require((folder/"exit").read_text().strip()=="0" and
                f"RELAY_PASS {key}" in (folder/"stdout.log").read_text().splitlines(),key)
    for code in ("D","I12","I16"):
        for i in range(5,9):
            key = f"{code}{i:02d}"
            require(f"REPLAY_PASS {key}" in (Path("work/replay")/key/"stdout.log").read_text().splitlines(),key)
else:
    verify("logs/analysis.sha256")
    collect("work/series06/*.json","work/series06/grid.npz","work/series06/grid-errors.tsv",
            "work/part??.sha256","logs/*.sha256","logs/*.utc","work/replay.json")
    def read(name):
        return json.loads((series/(name+".json")).read_text())
    for name in ("audit","verification","summary","steps","bounds","prediction","crosscheck"):
        require(read(name)["ok"],name)
    audit = read("audit")
    require(not audit["partial"] and set(audit["models"])==set(models) and
            audit["checked_trials"]==3192 and audit["cold_checked"]==84 and
            audit["legacy_subthreshold"]==456 and audit["legacy_firing"]==696, "audit")
    require(len(read("maps")["matched_U05_05"])==12 and read("grid")["pairs"]==459*419 and
            len(read("growth")["models"])==12 and read("pairs")["trials"]==20 and
            read("crosscheck")["matching_terminal_records"]==48,"series coverage")
    matched = json.loads(Path("work/replay.json").read_text())
    require(set(matched)=={"D","I12","I16"} and matched["D"]["reactions"]==42 and
            all(len(x["trials"])==42 for x in matched.values()),"replay")
    for folder in Path("logs").glob("revision*"):
        if folder.is_dir():
            collect(str(folder)+"/*")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-06-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-05')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
