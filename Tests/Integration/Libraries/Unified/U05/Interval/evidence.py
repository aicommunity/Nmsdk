"""Package U05.16 and verify every archived member on its host."""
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
series = Path('work/series16')
require(root.name == 'U05-16', 'wrong experiment')
verify('pre.sha256')
for listing in ("logs/previous.sha256", "logs/source.sha256", "logs/locked.sha256",
                "logs/revision.sha256"):
    verify(listing)
for name in ("prepare", "design", "train", "test"):
    verify(name+".sha256", "../U05-15/work/series15")
require(sha(Path('protocol/Protocol.md')) == '2b7117e1cdede3b8b99846e7460ee75097c9b21db3fd93383152b96b1665e5f9',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


def tables(keys, names):
    return {f"{key}/{name}.tsv" for key in keys for name in names.split()}


centers = (*range(37, 41), *range(53, 65))
d = {f"D{i}" for i in centers}
w = {f"W{g}{i}" for i in centers for g in (12, 16)}
ids = {f"T{g}{i:02d}" for i in centers for g in (12, 16)}
prepare = tables(d, "paths reference center growth probes") | tables(w, "paths threshold steps iterations anchor")
design = {key+"/design.txt" for key in d | w}
train = tables(ids, "arms steps iterations old scores cost reserve interval")
train.update(tables({key+"/"+variant for key in ids for variant in "R00 J01 J02".split()},
                    "paths train"))
test = tables(ids, "first test")
require([len(x) for x in (prepare, design, train, test)] == [240, 48, 448, 64], "file counts")
for stage, expected in (("prepare", prepare), ("design", design), ("train", train), ("test", test)):
    listing = series/(stage+".sha256")
    verify(listing.name, series)
    entries = listing.read_text().splitlines()
    require(len(entries) == len(expected) and {r[66:] for r in entries} == expected,
            stage+" inventory")
    print(stage, len(entries), sha(listing))
    files.add(listing)
require("INTERVAL_TRAIN_CHECKED" in Path("logs/train_checked.log").read_text().splitlines(),
        "control release")
collect("protocol/*", "pre.sha256", "tools/*", "logs/**/*")
for row in Path("logs/revision.sha256").read_text().splitlines():
    collect(row[66:])
if role == "native":
    verify("logs/active.sha256")
    for log in ("logs/source.sha256", "logs/active.sha256"):
        for row in Path(log).read_text().splitlines():
            collect(row[66:])
    collect("work/series16/**/*")
    for b in sorted(Path("logs").glob("build??")):
        require((b/"exit").read_text().strip() == "0", str(b))
    require("INTERVAL_CONTRACT_PASS" in Path("logs/contracts.log").read_text().splitlines(), "contracts")
    for stage in ("prepare", "train", "test"):
        require((series/(stage+".exit")).read_text().strip() == "0", stage)
    for stage, keys in (("direct", d), ("initial", w), ("train", ids), ("test", ids)):
        for key in keys:
            trial = series/key
            require((trial/(stage+".exit")).read_text().strip() == "0" and
                    f"INTERVAL_PASS {key} {stage}" in (trial/(stage+".log")).read_text().splitlines(), key)
    require({series/s for s in prepare | design | train | test} <= files, "missing native file")
else:
    verify("logs/baseline.sha256")
    verify("logs/verified.sha256")
    collect("work/series16/*.json", "work/series16/grid16.npz", "work/*.utc")
    files.update(series/s for s in prepare | design | train | test if Path(s).name not in
                 {"train.tsv", "test.tsv", "iterations.tsv", "probes.tsv", "anchor.tsv", "center.tsv"})

    def read(name):
        result = json.loads((series/(name+".json")).read_text())
        require(result["ok"], name)
        return result

    base, fit, live, maps, pairs = map(read, ("baseline", "train", "test", "maps16", "transfer16"))
    require(set(base["models"]) == d | w | ids, "preparation coverage")
    require(set(fit["models"]) == set(live["models"]) == set(maps["models"]) == ids, "model IDs")
    require(fit["matched_K2"] == 32 and fit["matched_previous_candidates"] == 24
            and fit["matched_previous_decisions"] == 40 and fit["decisions"] == 288
            and fit["candidates"] == 96 and fit["reserves"] == 768 and fit["intervals"] == 192
            and maps["direct_matches"] == live["compared"] == pairs["direct_matches"] == 14976
            and pairs["group_checks"] == 936 and pairs["training_records"] == 960+pairs["far_records"]
            and fit["records"] == 3*pairs["training_records"] and maps["matched_U05_15"] == 280
            and pairs["test_records"] == live["records"] == maps["distinct_direct_matches"]
            and live["records"] == 52*pairs["operating_pairs"], "active and grid coverage")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-16-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-16')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
