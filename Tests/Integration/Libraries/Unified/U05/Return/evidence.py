"""Package U05.17 and verify every archived member on its host."""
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
series = Path('work/series17')
require(root.name == 'U05-17', 'wrong experiment')
verify('pre.sha256')
for listing in ("logs/previous.sha256", "logs/source.sha256", "logs/locked.sha256",
                "logs/revision.sha256"):
    verify(listing)
for name in ("prepare", "design", "train", "test"):
    verify(name+".sha256", "../U05-16/work/series16")
require(sha(Path('protocol/Protocol.md')) == 'a3ade3479f32e1669a960537e4619eb6689c4706a9b0725510fa40e2555c8d90',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


def tables(keys, names):
    return {f"{key}/{name}.tsv" for key in keys for name in names.split()}


centers = (*range(37, 41), *range(53, 57), *range(65, 77))
d = {f"D{i}" for i in centers}
w = {f"W{g}{i}" for i in centers for g in (12, 16)}
ids = {f"T{g}{i:02d}" for i in centers for g in (12, 16)}
prepare = tables(d, "paths reference center growth probes") | tables(w, "paths threshold steps iterations anchor")
design = {key+"/design.txt" for key in d | w}
train = tables(ids, "arms steps iterations old scores cost reserve interval gate")
train.update(tables({key+"/"+variant for key in ids for variant in "R00 J01 J02".split()},
                    "paths train return"))
test = tables(ids, "first test")
require([len(x) for x in (prepare, design, train, test)] == [300, 60, 720, 80], "file counts")
for stage, expected in (("prepare", prepare), ("design", design), ("train", train), ("test", test)):
    listing = series/(stage+".sha256")
    verify(listing.name, series)
    entries = listing.read_text().splitlines()
    require(len(entries) == len(expected) and {r[66:] for r in entries} == expected,
            stage+" inventory")
    print(stage, len(entries), sha(listing))
    files.add(listing)
require("RETURN_TRAIN_CHECKED" in Path("logs/train_checked.log").read_text().splitlines(),
        "control release")
collect("protocol/*", "pre.sha256", "tools/*", "logs/**/*")
for row in Path("logs/revision.sha256").read_text().splitlines():
    collect(row[66:])
if role == "native":
    verify("logs/active.sha256")
    for log in ("logs/source.sha256", "logs/active.sha256"):
        for row in Path(log).read_text().splitlines():
            collect(row[66:])
    collect("work/series17/**/*")
    for b in sorted(Path("logs").glob("build??")):
        require((b/"exit").read_text().strip() == "0", str(b))
    require("RETURN_CONTRACT_PASS" in Path("logs/contracts.log").read_text().splitlines(), "contracts")
    for stage in ("prepare", "train", "test"):
        require((series/(stage+".exit")).read_text().strip() == "0", stage)
    for stage, keys in (("direct", d), ("initial", w), ("train", ids), ("test", ids)):
        for key in keys:
            trial = series/key
            require((trial/(stage+".exit")).read_text().strip() == "0" and
                    f"RETURN_PASS {key} {stage}" in (trial/(stage+".log")).read_text().splitlines(), key)
    require({series/s for s in prepare | design | train | test} <= files, "missing native file")
else:
    verify("logs/baseline.sha256")
    verify("logs/verified.sha256")
    collect("work/series17/*.json", "work/series17/grid17.npz", "work/*.utc")
    files.update(series/s for s in prepare | design | train | test if Path(s).name not in
                 {"train.tsv", "return.tsv", "test.tsv", "iterations.tsv", "probes.tsv", "anchor.tsv", "center.tsv"})

    def read(name):
        result = json.loads((series/(name+".json")).read_text())
        require(result["ok"], name)
        return result

    base, fit, live, maps, pairs = map(read, ("baseline", "train", "test", "maps17", "transfer17"))
    require(set(base["models"]) == d | w | ids, "preparation coverage")
    require(set(fit["models"]) == set(live["models"]) == set(maps["models"]) == ids, "model IDs")
    require(fit["matched_K2"] == 40 and fit["matched_previous_candidates"] == 48
            and fit["matched_previous_decisions"] == 32 and fit["decisions"] == 160
            and fit["candidates"] == 120 and fit["reserves"] == 960 and fit["intervals"] == 240
            and maps["direct_matches"] == live["compared"] == pairs["direct_matches"] == 10880
            and pairs["group_checks"] == 680 and pairs["training_records"] == 1200+pairs["far_records"]
            and fit["records"] == 3*(pairs["training_records"]+pairs["gate_records"])
            and fit["return_records"] == 480 and maps["matched_U05_16"] == 256
            and live["matched_previous_controls"] == 1024 and pairs["repeat_maps"] == 320
            and pairs["test_records"] == live["records"] == maps["distinct_direct_matches"]
            and live["repeated"] == pairs["repeat_traces"] == 8*pairs["operating_pairs"]
            and live["records"] == 68*pairs["operating_pairs"], "active and grid coverage")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-17-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-17')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
