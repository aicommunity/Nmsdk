"""Package the first U03 series on its research servers, with a member manifest."""
import hashlib
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import tarfile

root = Path.cwd()
assert sys.platform == 'linux' and not sys.flags.optimize and root.name=='U03'
role = {'M40':'native','user-X99':'packet','Elder-1':'stream'}[socket.gethostname()]
paths = {Path('pre.sha256')}

def files(pattern):
    found = {f for f in root.glob(pattern) if f.is_file() and not f.is_symlink()}
    assert found,pattern
    paths.update(f.relative_to(root) for f in found)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verified(manifest):
    subprocess.run(['sha256sum','--quiet','-c',manifest],check=True)

def succeeded(name):
    assert Path(name,'exit').read_text().strip()=='0', name

verified('pre.sha256')
assert sha(Path('protocol/Protocol.md'))=='757f05dbb21b88204f6f7e1cb3ef62780241e8c74c4cc019af1e6c900cb2c9ea'
files('protocol/*')
files('tools/*')
files('logs/verify01.log' if role=='packet' else 'logs/*/*')
if role=='stream':
    verified('logs/oracle01/inputs.sha256')
    assert Path('logs/oracle01/result.txt').read_text().strip()=='records=65536 steps=524288 hits=13568 differences=0'
elif role=='packet':
    assert json.loads(Path('summary/packet.json').read_text())['ok']
    files('summary/packet.json')
    files('work/packet*')
else:
    verified('protocol/build07.sha256')
    for folder in ('logs/build07','logs/iris04','work/packet04','work/general04'):
        succeeded(folder)
    for k in ('iris04','iris02'):
        report = json.loads(Path('work',k,'report.json').read_text())
        assert report['ok'] and report['expected']==report['observed']==39
    result = Path('work/general04/run.log').read_text()
    for part in ('live pass 1 hits 4 false 0','live pass 2 hits 4 false 0',
                 'recorded 4 training examples, 24 actual fronts','interrupted presentation rejected'):
        assert part in result
    assert sha(Path('work/packet04/packet-out.txt'))=='65a7da0703e9b666aaab4259781ae211987c28e383fb07b56f8b14cce349afa1'
    for pat in ('work/*.txt','work/iris*/*.json','work/iris*/shard*/*','work/general*/*','work/packet*/*',
                'src/Tests/Integration/Libraries/Unified/U03/*','captures/build07/*.ini'):
        files(pat)
    for name in ('NMultiInputPatternLearner.h','NMultiInputPatternLearner.cpp',
                 'TimeLearner/UnifiedPacket.h','MultiInputPattern.h'):
        files('src/Libraries/Nmsdk-PulseLib/Core/'+name)

manifest = ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in sorted(paths)).encode()
archive = Path('U03-'+role+'.tar.gz')
with tarfile.open(archive,'x:gz') as bundle:
    info = tarfile.TarInfo('contents.sha256')
    info.size = len(manifest)
    bundle.addfile(info,io.BytesIO(manifest))
    for f in sorted(paths):
        assert f.resolve().is_relative_to(root)
        bundle.add(f,f.as_posix(),recursive=False)
with tarfile.open(archive,'r:gz') as bundle:
    assert bundle.extractfile('contents.sha256').read()==manifest
    for f in sorted(paths):
        assert hashlib.sha256(bundle.extractfile(f.as_posix()).read()).hexdigest()==sha(f)
print(archive,archive.stat().st_size,sha(archive),len(paths))
