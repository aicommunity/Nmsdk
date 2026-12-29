"""Package U05.05 and verify every archived member on its host."""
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
series = Path('work/series05')
require(root.name == 'U05-05', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
prior = Path("../U05-04/work/series04")
verify("trace.sha256" if role == "native" else "../series04.sha256", prior)
require(sha(Path('protocol/Protocol.md')) == '4cd8919410fbb3c199a37daf9c523017dfc345bae24dc1b467a5a0145e63adf6',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


trace = series/'trace.sha256' if role == 'native' else Path('work/series05.sha256')
verify(str(trace.resolve()), series)
lines = trace.read_bytes().splitlines(keepends=True)
codes = ("D","S12","R12","S16","R16")
expected = {"stem12.tsv","stem16.tsv"}
for code in codes:
    fields = ["design.txt","paths.tsv","threshold.tsv","trace.tsv","cold.tsv"]
    if code=="D":
        fields.extend(["growth.tsv","probes.tsv"])
    if code.startswith("R"):
        fields.extend(["alignment.tsv","adapt.tsv"])
    expected.update(f"{code}{i:02d}/{name}" for i in range(1,17) for name in fields)
require(len(lines) == len(expected) and {r[66:].decode().strip() for r in lines} == expected,
        "incomplete traces")
print("data", len(lines), hashlib.sha256(b''.join(sorted(lines))).hexdigest())
for i in range(1,9):
    for name in ("design.txt","paths.tsv","growth.tsv","probes.tsv"):
        require(sha(prior/f"V20{i if i<=4 else i+8:02d}"/name)==sha(series/f"D{i:02d}"/name),
                "reference changed")
collect('pre.sha256', 'protocol/*', 'tools/*', 'logs/*.log', str(trace))
if role == 'native':
    verify(str(series / 'inputs.sha256'))
    for p in ['logs/build02/exit', 'work/series05/exit']:
        require(Path(p).read_text().strip() == '0', p)
    verify("matched.sha256","work/matched/run")
    collect("work/matched/runtime/*","work/pairs/runtime/*","work/replay/runtime/*")
    collect("work/matched/run/*/*.tsv","work/matched/run/*/*.log","work/matched/run/matched.sha256")
    for p in ["logs/build_extra01.py","logs/build_extra02.py","logs/replay01.cpp","logs/replay02.cpp"]:
        if Path(p).is_file():
            collect(p)
    collect('work/series05/[DSR]*/*', 'work/series05/*', 'work/series05/runtime/*', 'logs/build*/*',
            'work/series05/scan*/stdout.log','work/series05/scan*/stderr.log',
            'src/Tests/Integration/Libraries/Unified/U05/Stem/*.cpp','work/pairs/run/*.tsv',
            'work/replay/run/*.tsv','work/pairs/run/pairs.sha256','work/replay/run/replay.sha256')
    for line in (series/'inputs.sha256').read_text().splitlines():
        p = line.split('  ', 1)[1]
        if p.startswith('src/'):
            collect(p)
    for code in codes:
        for i in range(1,17):
            folder=series/f"{code}{i:02d}"
            require((folder/'exit').read_text().strip()=='0' and
                    f'STEM_PASS {folder.name}' in (folder/'stdout.log').read_text().splitlines(),str(folder))
    for label in ('pairs','replay'):
        verify(label+'.sha256', 'work/'+label+'/run')
    require("REPLAY_PASS" in Path("logs/replay02.log").read_text(),"D12 replay")
else:
    verify("logs/analysis.sha256")
    verify("pairs.sha256","work")
    verify("replay.sha256","work/replay")
    verify("matched.sha256","work/matched")
    for p in ("logs/matched01.py","logs/evidence01.py","logs/evidence02.py"):
        if Path(p).is_file():
            collect(p)
    collect("work/matched.json","work/matched/matched.sha256")
    collect("work/series05/*.json", "work/series05/grid.npz","work/series05/grid-errors.tsv",
            "work/part??.sha256","logs/*.sha256","logs/*.utc","work/pairs.json","work/replay.json",
            "work/pairs.sha256","work/replay/replay.sha256")
    def read(name):
        return json.loads((series/(name+'.json')).read_text())
    paired, replay, matched = (json.loads(Path("work", name+".json").read_text())
                               for name in ("pairs", "replay", "matched"))
    require(len(paired["pairs"])==4 and len(replay)==17 and set(matched)==set(codes),
            "supplement coverage")
    grid = read("grid")
    for code, result in matched.items():
        ids = {f"{code}{i:02d}" for i in range(9,13)}
        admitted = {key for key in ids if grid["models"][key]["admitted"][1]}
        records = result["individual"]
        require(set(result["excluded"])==ids-admitted and set(records)==set(replay) and
                all(set(r)==admitted for r in records.values()) and
                result["hits"]==sum(any(r.values()) for r in records.values()),
                "matched coverage "+code)
    require(all(v["native"]==matched["D"]["individual"][key] for key,v in replay.items()),
            "direct replay mismatch")
    audit = read("audit")
    require(audit["ok"] and not audit["partial"] and audit["checked_models"]==80 and
            audit["checked_trials"]==3040 and audit["cold_checked"]==80 and
            audit["legacy_subthreshold"]==272 and audit["legacy_firing"]==200, "audit")
    require(read("summary")["ok"] and read("crosscheck")["ok"] and read("alignment")["ok"] and
            read("grid")["pairs"]==459*419 and len(read("growth")["models"])==16 and
            read("stem")["checked_rows"]==1756,"verification")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-05-'+role+'.tar.gz')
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
