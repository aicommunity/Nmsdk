"""Package U05.13 and verify every archived member on its host."""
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
series = Path('work/series13')
require(root.name == 'U05-13', 'wrong experiment')
verify('pre.sha256')
for listing in ("logs/previous.sha256", "logs/source.sha256", "logs/locked.sha256",
                "work/queries.sha256", "logs/revision.sha256"):
    verify(listing)
verify("trace.sha256", "../U05-12/work/series12")
prior = Path("../U05-09/work/series09")
verify("trace.sha256" if role == "native" else "../series09.sha256", prior)
require(sha(Path('protocol/Protocol.md')) == '35028d6628bba13ea0403fbb947396154d49ee754f50d71590c6da6b11b17125',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


ids = {f"T{gain}{i:02d}" for i in range(1,29) for gain in (12,16)}
train = {key+"/"+f for key in ids for f in ("steps.tsv", "arms.tsv", "last.tsv")}
train.update(f"{key}/S{n:02d}/{name}.tsv" for key in ids for n in range(6)
             for name in ("paths", "train"))
test = {key+"/"+f for key in ids for f in ("test.tsv", "first.tsv")}
require(len(train) == 840 and len(test) == 112, "file counts")
for stage, expected in (("train", train), ("test", test)):
    listing = series/(stage+".sha256")
    verify(listing.name, series)
    entries = listing.read_text().splitlines()
    require(len(entries) == len(expected) and {r[66:] for r in entries} == expected,
            stage+" inventory")
    print(stage, len(entries), sha(listing))
    parts = sorted(Path("work").glob(stage+"??.sha256"))
    if parts:
        require(sorted(r for part in parts for r in part.read_text().splitlines())
                == sorted(entries), stage+" transfer manifests")
        files.update(parts)

require(len(Path("work/queries.tsv").read_text().splitlines()) == 22849, "choice coverage")
require("MARGIN_TRAIN_CHECKED" in Path("logs/train_checked.log").read_text().splitlines(),
        "control release")
collect("protocol/*", "pre.sha256", "tools/*", "logs/*", "work/queries.*",
        "work/series13/train.sha256", "work/series13/test.sha256")
for row in Path("logs/revision.sha256").read_text().splitlines():
    collect(row[66:])
if role == "native":
    verify("logs/active.sha256")
    for log in ("logs/source.sha256", "logs/active.sha256"):
        for row in Path(log).read_text().splitlines():
            collect(row[66:])
    collect("logs/build*/*", "work/series13/*", "work/series13/T*/*")
    files.update(series/s for s in train | test)
    for name in ("logs/build01/exit", "logs/build02/exit"):
        require(Path(name).read_text().strip() == "0", name)
    require("PROBE_REPLAY_PASS" in Path("logs/queries.log").read_text(), "adaptive replay")
    for stage in ("train", "test"):
        require((series/(stage+".exit")).read_text().strip() == "0", stage)
        for key in ids:
            trial = series/key
            require((trial/(stage+".exit")).read_text().strip() == "0" and
                    f"MARGIN_PASS {key} {stage}" in (trial/(stage+".log")).read_text().splitlines(),
                    key)
else:
    verify("logs/post.sha256")
    collect("work/*.json", "work/series13/*.json", "work/series13/grid13.npz",
            "work/series13/T*/arms.tsv", "work/series13/T*/first.tsv",
            "work/series13/T*/steps.tsv", "work/series13/T*/last.tsv",
            "work/series13/T*/S*/paths.tsv")
    def read(path):
        result = json.loads(path.read_text())
        require(result["ok"], str(path))
        return result
    query = read(Path("work/check_queries.json"))
    require(query["matched"] == 22848 and query["checked_choices"] == 57120 and
            query["checked_deadline_rows"] == 6120, "adaptive check")
    fit, live, maps, pairs = [read(series/(f+".json")) for f in ("train", "test", "maps13", "compare")]
    require(set(fit["models"]) == set(live["models"]) == set(maps["models"]) == ids,
            "model IDs")
    require(fit["matched_K2"] == 56 and fit["records"] == 7392 and
            maps["direct_matches"] == live["records"] == 4704 and
            pairs["corners"] == 4704 and pairs["groups"] == 294 and maps["matched_U05_12"] == 224, "active and grid coverage")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-13-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-13')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
