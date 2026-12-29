"""Package U05.03 and verify every archived member on its host."""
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
series = Path('work/series03')
require(root.name == 'U05-03', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
prior = Path("../U05/work/series01")
verify("trace.sha256" if role == "native" else "../series01.sha256", prior)
verify("trace.sha256" if role == "native" else "../series02.sha256", "../U05-02/work/series02")
require(sha(Path('protocol/Protocol.md')) == 'e0ff94f96345370ae7956320867ef2a8e82b5204ee3a1b27f12a2cdcb6cdbb80',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


trace = series/'trace.sha256' if role == 'native' else Path('work/series03.sha256')
verify(str(trace.resolve()), series)
lines = trace.read_bytes().splitlines(keepends=True)
expected = {f"{code}{i:02d}/{name}" for code in ("A","H","C10","C20","V10","V20") for i in range(1,9)
            for name in ("design.txt","paths.tsv","threshold.tsv","trace.tsv","growth.tsv","probes.tsv","cold.tsv")}
require(len(lines) == len(expected) and {r[66:].decode().strip() for r in lines} == expected,
        "incomplete traces")
print("data", len(lines), hashlib.sha256(b''.join(sorted(lines))).hexdigest())
for name in expected:
    if name[0] in "AH" and int(name[1:3])<=4 and name.endswith(("design.txt","paths.tsv")):
        require(sha(prior/name)==sha(series/name), "design changed")
collect('pre.sha256', 'protocol/*', 'tools/*', 'logs/*.log', str(trace))
if role == 'native':
    verify(str(series / 'inputs.sha256'))
    for p in ['logs/build03/exit', 'work/series03/exit']:
        require(Path(p).read_text().strip() == '0', p)
    collect('work/series03/[AHCV]*/*', 'work/series03/*', 'work/series03/runtime/*', 'logs/build*/*')
    for line in (series/'inputs.sha256').read_text().splitlines():
        p = line.split('  ', 1)[1]
        if p.startswith('src/'):
            collect(p)
    for code in ('A','H','C10','C20','V10','V20'):
        for i in range(8):
            path = series/f'{code}{i+1:02d}'
            require((path/'exit').read_text().strip() == '0' and
                    f'WIDTH_PASS {code}{i+1:02d}' in (path/'stdout.log').read_text().splitlines(), str(path))
else:
    verify("logs/analysis.sha256")
    collect("work/series03/*.json", "work/series03/grid.npz", "work/part??.sha256",
            "logs/*.sha256", "logs/*.utc")
    def read(name):
        return json.loads((series/(name+'.json')).read_text())
    audit = read("audit")
    require(audit["ok"] and not audit["partial"] and audit["checked_models"]==48 and
            audit["checked_trials"]==1440 and audit["cold_checked"]==48 and
            audit["legacy_subthreshold"]==208 and audit["legacy_firing"]==272, "audit")
    require(read("summary")["ok"] and read("crosscheck")["ok"] and
            read("grid")["pairs"]==459*419 and len(read("growth")["models"])==48 and
            len(read("margin"))==6, "verification")

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-03-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-03')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
