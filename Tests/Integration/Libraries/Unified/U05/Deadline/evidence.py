"""Package U05.12 and verify every archived member on its host."""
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
series = Path('work/series12')
require(root.name == 'U05-12', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
verify("probes.sha256")
prior = Path("../U05-09/work/series09")
verify("trace.sha256" if role == "native" else "../series09.sha256", prior)
require(sha(Path('protocol/Protocol.md')) == '72e51e6749a1c0160ae0a66d8db182c406938cbf68887c858a4c16fedfdae983',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


ids = {f"T{gain}{i:02d}" for i in range(1,29) for gain in (12,16)}
domain = Path("domain")
expected = set()
for key in ids:
    expected.update(key+"/"+f for f in ("steps.tsv","iterations.tsv","before.tsv","choices.tsv","probes.tsv"))
    for branch in ("A00","N20","M20"):
        if branch!="A00" and not (series/key/branch).is_dir():
            continue
        expected.update(key+"/"+branch+"/"+f for f in
                        ("paths.tsv","design.txt","threshold.tsv","trace.tsv","back.tsv","shift.tsv"))
    require(sha(domain/key/"choices.tsv")==sha(series/key/"choices.tsv"), key+" integer/active choices")
    require(sha(domain/key/"steps.tsv")==sha(series/key/"steps.tsv"), key+" integer/active")
for folder, nameset in ((domain,{k+"/"+f for k in ids for f in ("steps.tsv","choices.tsv")}),(series,expected)):
    listing = folder/"trace.sha256"
    verify("trace.sha256",folder)
    lines = listing.read_text().splitlines()
    require(len(lines)==len(nameset) and {r[66:] for r in lines}==nameset and
            lines==sorted(lines,key=lambda r:r[66:]),str(folder)+" inventory")
    print(folder,len(lines),sha(listing))
collect("pre.sha256","probes.sha256","protocol/*","tools/*","logs/*.log","domain/trace.sha256",
        "domain/T*/steps.tsv","domain/T*/choices.tsv","work/series12/trace.sha256")
if role=="native":
    collect("logs/build*/*")
    require((domain/"inputs.sha256").read_text().replace("domain/runtime/", "work/series12/runtime/") ==
            (series/"inputs.sha256").read_text(), "build or inputs changed")
    for folder in (domain,series):
        verify(str(folder/"inputs.sha256"))
        for name in ("logs/build01/exit","logs/build02/exit","logs/build03/exit",str(folder/"exit")):
            require(Path(name).read_text().strip()=="0",name)
        collect(str(folder)+"/*",str(folder)+"/runtime/*",str(folder)+"/T*/*")
        for key in ids:
            trial=folder/key
            require((trial/"exit").read_text().strip()=="0" and
                    f"DEADLINE_PASS {key}" in (trial/"stdout.log").read_text().splitlines(),key)
        for line in (folder/"inputs.sha256").read_text().splitlines():
            p=line[66:]
            if p.startswith("src/"):
                collect(p)
    collect("work/series12/T*/A00/*")
    files.update(series/s for s in expected)
    for label in ("failed","probe"):
        for p in Path("logs").glob(label+"??"):
            collect(str(p)+"/**/*")
    for f in (series/"runtime").iterdir():
        require(sha(f)==sha(domain/"runtime"/f.name),"same executable")
    require("'ok': True" in Path("logs/integer_checked.log").read_text(),"integer control")
else:
    verify("trace.sha256","../U05-11/domain")
    verify("trace.sha256","../U05-11/work/series11")
    for label in ("analysis","checks01","locked"):
        verify(f"logs/{label}.sha256")
    collect("domain/*","work/series12/*.json","work/series12/grid.npz","work/series12/grid-errors.tsv","work/series12/deadlines.csv",
            "work/part??.sha256","logs/*.sha256","logs/*.utc")
    for p in Path("logs").glob("revision*"):
        if p.is_dir():
            collect(str(p)+"/**/*")
    def read(path):
        r=json.loads(path.read_text())
        require(r["ok"],str(path))
        return r
    replay,terminal,grid,maps,cross=[read(series/(name+".json"))
        for name in ("replay","terminal","grid","maps","crosscheck")]
    require(replay["matched_integer"]==read(domain/"replay.json")["series"]==168,"replay")
    require(replay["choices"]==57120 and cross["checked_rows"]==
            read(series/"deadlines.json")["rows"]==6120,"schedule")
    require(read(domain/"centers.json")["samples"]==56,"supplement")
    require(terminal["checked_models"]==grid["transitions"]==56 and
            terminal["structures"]==grid["structures"]==cross["structures"] and
            grid["overlaps"]==maps["overlaps"]==cross["overlaps"] and
            grid["cells"]==maps["cells"]==cross["cells"],"coverage")
    require(grid["shift_overlaps"]==cross["shift_overlaps"]==terminal["shifted_trials"],"new inputs")
    require(set(replay["models"])==set(terminal["models"])==set(grid["models"])==ids,"model IDs")
    require(len(expected)==56*5+6*terminal["structures"], "file count")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-12-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-12')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
