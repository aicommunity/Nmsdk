"""Package U05.02 and verify every archived member on its host."""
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
series = Path('work/series02')
require(root.name == 'U05-02', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
prior = Path("../U05/work/series01")
verify("trace.sha256" if role == "native" else "../series01.sha256", prior)
require(sha(Path('protocol/Protocol.md')) == '5b5fb7c924fbf4b387e9be083a952a894698fc02acde8ba0d521444065259dce',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


trace = series/'trace.sha256' if role == 'native' else Path('work/series02.sha256')
verify(str(trace.resolve()), series)
lines = trace.read_bytes().splitlines(keepends=True)
expected = {f"{code}{i:02d}/{name}" for code in "IFDSRAH" for i in range(1, 5)
            for name in ("design.txt", "paths.tsv", "threshold.tsv", "trace.tsv")}
require(len(lines) == len(expected) and {r[66:].decode().strip() for r in lines} == expected,
        "incomplete traces")
print("data", len(lines), hashlib.sha256(b''.join(sorted(lines))).hexdigest())
for name in expected:
    if name.endswith(("design.txt", "paths.tsv")):
        require(sha(prior/name)==sha(series/name), "design changed")
collect('pre.sha256', 'protocol/*', 'tools/*', 'logs/*.log', str(trace))
if role == 'native':
    verify(str(series / 'inputs.sha256'))
    for p in ['logs/build02/exit', 'work/series02/exit']:
        require(Path(p).read_text().strip() == '0', p)
    collect('work/series02/???/*', 'work/series02/*', 'work/series02/runtime/*', 'logs/build*/*')
    for line in (series/'inputs.sha256').read_text().splitlines():
        p = line.split('  ', 1)[1]
        if p.startswith('src/'):
            collect(p)
    for code in 'IFDSRAH':
        for i in range(4):
            path = series/f'{code}{i+1:02d}'
            require((path/'exit').read_text().strip() == '0' and
                    f'THRESHOLD_PASS {code}{i+1:02d}' in (path/'stdout.log').read_text().splitlines(), str(path))
else:
    verify("logs/prediction.sha256")
    verify("logs/predicted.sha256")
    verify("logs/analysis.sha256")
    collect('work/series02/*.json', 'work/series02/grid.npz', 'work/prediction01/*.json',
            'work/prediction01/???/threshold.tsv', 'logs/*.sha256', 'logs/*.utc')
    def read(name):
        return json.loads((series/(name+'.json')).read_text())
    audit = read('audit')
    require(audit['ok'] and audit['checked_trials']==728 and audit['checked_models']==28 and
            audit['legacy_subthreshold']==336 and audit['legacy_firing']==252 and
            audit['first_checked']==17*sum(sum(m['admitted']) for m in audit['models'].values()),
            'verification')
    require(read('sweep')['unique']==3488 and read('sweep')['by_source']==3496 and
            len(read('summary')['models'])==28 and len(read('margin')['groups'])==7, 'coverage')

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-02-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05-02')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
