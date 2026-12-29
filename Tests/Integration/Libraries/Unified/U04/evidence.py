"""Package the U04 reference run, including failed-run diagnostics, on its host."""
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
require(root.name == 'U04', 'wrong experiment')
verify('pre.sha256')
verify('trace.sha256', series)
require(sha(Path('protocol/Protocol.md')) == '71611f2849f61dd2738ba017a05a5a83082463c944086dc9c9cdcd00904627f7',
        'wrong protocol')
files = set()


def collect(*patterns):
    for pattern in patterns:
        paths = {p for p in Path('.').glob(pattern) if p.is_file() and not p.is_symlink()}
        require(paths, pattern)
        files.update(paths)


collect('pre.sha256', 'protocol/*', 'tools/*', 'logs/*.log', 'work/series03/trace.sha256')
if role == 'native':
    verify(str(series / 'inputs.sha256'))
    for p in ['logs/build04/exit', 'work/series03/exit']:
        require(Path(p).read_text().strip() == '0', p)
    collect('work/series03/m??.*', 'work/series*/m??/*.log', 'work/series*/m??/exit',
            'work/series*/*.sha256', 'work/series*/build', 'work/series*/exit',
            'work/series*/*.utc', 'work/series*/run.log', 'work/series03/runtime/*.ini',
            'logs/build*/*', 'captures/build03/*', 'src/Libraries/Nmsdk-PulseLib/Core/NSegmentedPatternLearner.*',
            'src/Libraries/Nmsdk-PulseLib/Core/NPulseLibrary.*', 'src/Libraries/Nmsdk-PulseLib/Core/MultiInputPattern.h',
            'src/Tests/Integration/Libraries/Unified/U04/test.cpp', 'src/Tests/Integration/Libraries/CMakeLists.txt')
    for n in range(1, 5):
        model = f'm{n:02d}'
        require('U04_PASS '+model in (series/model/'stdout.log').read_text(), 'missing case')
        for other in (['series01', 'series02'] if n == 1 else ['series02']):
            for ext in ('.tsv', '.paths', '.design', '.threshold'):
                file = model+ext
                old = Path('work')/other/model/file
                if sha(old) != sha(series/file):
                    files.add(old)
    collect('work/previous.sha256')
else:
    verify('replay.sha256', 'work/replay01')
    verify('files.sha256', 'work/replay01')
    collect('work/replay01/*', 'captures/initial/audit.py')
    collect('work/series03/*.json', 'work/check*/equations.json', 'work/check*/trace.sha256')
    audit = json.loads((series/'audit.json').read_text())
    require(audit['reloads'] == 4 and json.loads((series/'equations.json').read_text())['ok'], 'verification')

names = sorted(files)
manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in names).encode()
archive = Path('U04-'+role+'.tar.gz')
with tarfile.open(archive, 'x:gz', compresslevel=5) as tf:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    tf.addfile(info, io.BytesIO(manifest))
    for f in names:
        require(f.resolve().is_relative_to(root), 'outside U04')
        tf.add(f, f.as_posix(), recursive=False)
with tarfile.open(archive, 'r|gz') as tf:
    pending = {f.as_posix(): sha(f) for f in names}
    pending['contents.sha256'] = hashlib.sha256(manifest).hexdigest()
    for entry in tf:
        require(digest(tf.extractfile(entry)) == pending.pop(entry.name), entry.name)
    require(not pending, 'incomplete archive')
print(archive, archive.stat().st_size, sha(archive), len(names))
