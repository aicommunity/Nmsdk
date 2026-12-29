"""Assemble the server-side U02 record. Do not copy raw data to the document tree."""
from pathlib import Path
import hashlib
import io
import json
import subprocess
import sys
import tarfile

root = Path.cwd()
assert sys.platform=='linux' and not sys.flags.optimize
role = sys.argv[1]
summary = Path('summary')
tools = Path('tools')
work = Path('work')
frozen = Path('frozen')
logs = Path('logs')
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original = {
    'iris':'e3d62ee9f8dc9f92b7d6e5df3a22d722dd20e1f8fc7f4c0b4974c44db166ca54',
    'packet':'f56f9edce136b3398300199ed184791abc5f597886c0ed4e7335efe615763a20',
    'native':'ba98bc86d05ebaf9bca98782227e97d331662173586248b190108f90740574b5'
}
assert sha(Path('frozen.sha256'))==original[role]
subprocess.run(['sha256sum','-c','--quiet','frozen.sha256'],check=True)
paths = {Path('frozen.sha256')}

def include(folder,pattern='**/*'):
    items = {f for f in folder.glob(pattern) if f.is_file() and not f.is_symlink()}
    assert items,(folder,pattern)
    paths.update(items)

def completed(*names):
    for name in names:
        assert (logs/name/'exit').read_text().strip()=='0', name
        include(logs/name)

def report(name):
    folder = summary/name
    include(folder,'*.csv' if name=='controls01' else '*.json')
    for f in folder.iterdir():
        if f.suffix in {'.csv','.txt'}:
            paths.add(f)
    if name!='controls01':
        record = json.loads((folder/'report.json').read_text())
        if 'audit' in record:
            assert record['audit']==sha(tools/'audit.py') and not record['deviations']
    if name=='signals01':
        assert not record['differences']

include(frozen)
include(tools,'*')
if role=='iris':
    completed('iris','iterations01','sensitivity02','outside01')
    if (logs/'sensitivity01').is_dir():
        completed('sensitivity01')
        report('sensitivity01')
        assert sha(summary/'sensitivity01/pairs.csv')==sha(summary/'sensitivity02/pairs.csv')
    for k in ('iris02','iterations01','sensitivity02','outside01'):
        report(k)
    paths.update(work/x for x in ('panel.csv','sequence.csv','fronts.csv'))
elif role=='packet':
    completed('packet','known','controls01','signals01')
    for k in ('packet02','controls01','signals01'):
        report(k)
    include(work,'gh-*.csv')
    paths.update(work/x for x in ('check.csv','groups.json','packets.jsonl'))
else:
    completed('fronts04','observe01')
    report('fronts01')
    if (logs/'native/exit').read_text().strip()=='2':
        # The original M40 launcher was replaced while waiting for the nine
        # processes. Only its separately checked, pinned run is eligible.
        include(logs/'native')
        completed('postcheck01')
        assert sha(logs/'native/run.txt')=='813b0f31af3632921e04b2278e7c0754a305da4d5dfa10971ef3bf592afeeb0c'
        record = json.loads((summary/'native02/report.json').read_text())
        assert record['launcher_exit']==2 and record['missed_checksum_performed']
        assert record['shards_passed']==len(record['xml'])==9
        for shard,digest in record['xml'].items():
            assert sha(work/'native'/shard/'tests.xml')==digest
        report('native02')
    else:
        completed('native')
        report('native01')
    # Keep unsuccessful trials separate. No input was changed to obtain a pass.
    for k in ('fronts','fronts02','fronts03'):
        include(logs/k)
    for pattern in ('shard*/run.log','shard*/tests.xml','shard*/exit','build.sha256','runtime/*.ini'):
        include(work/'native',pattern)
    for pattern in ('*.json','*.jsonl','*.csv','*.log','runtime/*.ini'):
        include(work/'fronts04',pattern)
    for pattern in ('mode*/test.log','mode*/tests.xml','src/Tests/Integration/Libraries/*.cpp'):
        include(work/'observe01',pattern)
    paths.update([work/'measured.csv',summary/'observations.tar.gz',summary/'packets.jsonl'])
manifest = ''.join(sha(p)+'  '+p.as_posix()+'\n' for p in sorted(paths)).encode()
name = Path('U02-'+role+'.tar.gz')
with tarfile.open(name,'x:gz',compresslevel=3) as bundle:
    info = tarfile.TarInfo('evidence.sha256')
    info.size = len(manifest)
    bundle.addfile(info,io.BytesIO(manifest))
    for p in sorted(paths):
        assert p.is_file() and p.resolve().is_relative_to(root)
        bundle.add(p,p.as_posix(),recursive=False)
with tarfile.open(name,'r:gz') as bundle:
    assert bundle.extractfile('evidence.sha256').read()==manifest
    for p in sorted(paths):
        assert hashlib.sha256(bundle.extractfile(p.as_posix()).read()).hexdigest()==sha(p)
print(name,len(paths),name.stat().st_size,sha(name))
