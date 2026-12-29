"""Package the U05 reference run, and comparison on its host."""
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
series = Path('work/series01')
require(root.name == 'U05', 'wrong experiment')
verify('pre.sha256')
verify("protocol/previous.sha256")
verify("trace.sha256", "../U04/work/series03")
require(sha(Path('protocol/Protocol.md')) == '2684bf05c742e867ebcc496795a199ddc314c733744558a7ff5f0e19a7392555',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


trace = series/'trace.sha256' if role == 'native' else Path('work/series01.sha256')
verify(str(trace.resolve()), series)
lines = trace.read_bytes().splitlines(keepends=True)
require(len(lines) == 196 and hashlib.sha256(b''.join(sorted(lines))).hexdigest() ==
        'd254fda42b34da96809b32fc3c31f6b5879a8919b9141f433b0233b6096aff4b', 'different series')
collect('pre.sha256', 'protocol/*', 'tools/*', 'logs/*.log', str(trace))
if role == 'native':
    verify(str(series / 'inputs.sha256'))
    for p in ['logs/build03/exit', 'work/series01/exit']:
        require(Path(p).read_text().strip() == '0', p)
    collect('work/series01/???/*', 'work/series01/*', 'work/series01/runtime/*', 'logs/build*/*')
    for line in (series/'inputs.sha256').read_text().splitlines():
        p = line.split('  ', 1)[1]
        if p.startswith('src/'):
            collect(p)
    for code in 'IFDSRAH':
        for i in range(4):
            path = series/f'{code}{i+1:02d}'
            require((path/'exit').read_text().strip() == '0' and
                    f'U05_PASS {code}{i}' in (path/'stdout.log').read_text().splitlines(), str(path))
else:
    collect('work/series01/*.json')
    def read(name):
        return json.loads((series/(name+'.json')).read_text())
    require(read('equations')['ok'] and read('equations')['checked_trials']==364 and
            read('growth')['total']==840 and read('growth')['probes']==196 and
            read('summary')['ok'] and not read('summary')['incomplete_groups'] and
            len(read('ablation')['models'])==8 and read('description')['same_S_R'], 'verification')

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U05-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=3) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U05')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
