"""Refresh scalar readback on private copies. Preserve every earlier report."""
import csv
import gzip
import hashlib
import io
import os
from pathlib import Path
import shutil
import sys

audit = Path('Docs/Audit/Branch-History')


def records(name):
    with (audit/(name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(base, release):
    assert base.is_relative_to(Path('.lab').resolve())
    base.mkdir()
    for part in ('ClDesc','Styles','RTlibs','Platform/Win'):
        src = release/part
        if not src.is_dir():
            src = Path('Bin')/part
        shutil.copytree(src,base/'Bin'/part,ignore=shutil.ignore_patterns(
            '*.log','*.dmp','*.pdb','EventsLog','*.projecthist'))
    exe = base/'Bin/Platform/Win/NeuroModelerConsole.exe'
    assert sha(exe)==sha(release/'Platform/Win'/exe.name)
    os.environ['NM_CONSOLE'] = str(exe)
    import recheck
    assert recheck.exe==exe and len(recheck.projects)==76
    def capture(name,header,rows):
        if name=='Configuration-Decisions':
            with (base/'values.csv').open('w',encoding='utf-8-sig',newline='') as stream:
                csv.writer(stream).writerows([header.split(),*rows])
        if name in ('Nonfinite-Profile','Full-Profile'):
            with (base/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as stream:
                csv.writer(stream).writerows([header.split(),*rows])
    recheck.write=capture
    recheck.check(base/'profiles')


def state_replay(base):
    from native import execute
    exe = base/'Bin/Platform/Win/NeuroModelerConsole.exe'
    results = []
    for i,row in enumerate(records('Scalar-Release-Projects')):
        first = base/'profiles'/str(i)
        if b"Can't open states file:" not in (first/'run.log').read_bytes():
            continue
        src = Path('Bin')/row['project']
        assert sha(exe)==row['console_sha256']
        for mode,folder in [('archived',src),('first_save',first)]:
            if not (folder/'States_00.xml').is_file():
                continue
            d = base/'state-replay'/str(i)/mode
            d.mkdir(parents=True,exist_ok=True)
            assert not any(d.iterdir())
            for name in ['Interface.xml','Model_00.xml','Parameters_00.xml']:
                shutil.copyfile(src/name,d/name)
            raw = (src/'project.ini').read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
            import re
            assert not re.search(rb'([A-Za-z]:[\\/]|[.][.][\\/])',raw)
            (d/'project.ini').write_bytes(raw)
            shutil.copyfile(folder/'States_00.xml',d/'States_00.xml')
            execute(exe,d,['-s','-t','0.001','-S','-x'],d/'run.log')
            log = (d/'run.log').read_bytes()
            print(i,mode,len(log),flush=True)
            for name in ('Model_00.xml','Parameters_00.xml'):
                results.append([row['project'],mode,sha(folder/'States_00.xml'),name,
                                sha(first/name),sha(d/name),sha(first/name)==sha(d/name),len(log.splitlines())])
    assert len(results)==6 and all(r[-2] and not r[-1] for r in results)
    with (audit/'Scalar-Release-States.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        csv.writer(stream,lineterminator='\n').writerows([
            'project source state_sha256 file without_state with_state identical log_lines'.split(),*results])


def export(base):
    from collections import Counter
    from lxml import etree
    def load(name):
        with (base/(name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
            return list(csv.DictReader(stream))
    def save(name,fields,rows,compressed=False):
        data = io.StringIO()
        csv.writer(data,lineterminator='\n').writerows([fields.split(),*rows])
        raw = data.getvalue().encode('utf-8-sig')
        p = audit/('Scalar-Release-'+name+'.csv')
        if compressed:
            p = p.with_suffix('.csv.gz')
            raw = gzip.compress(raw,mtime=0)
        p.write_bytes(raw)

    binary = sha(base/'Bin/Platform/Win/NeuroModelerConsole.exe')
    assert not load('Nonfinite-Profile')
    projects = load('Full-Profile')
    assert len(projects)==len(records('XML-Reload-Projects'))==76
    hashes, folders, logrows = [], {}, []
    for i,(current,prior) in enumerate(zip(projects,records('XML-Reload-Projects'),strict=True)):
        d = base/'profiles'/str(i)
        project = current['project']
        assert project==prior['project']==(d/'verified').read_text(encoding='utf-8')
        assert current['exit']=='0' and not current['missing_classes']
        log = (d/'run.log').read_bytes()
        assert b'waiting timed out' not in log and b'name not found:' not in log
        folders[Path(project)] = d
        logrows.append([Path(project).as_posix(),current['exit'],current['equal'],current['changed'],
                        current['unavailable'],current['invalid_cable_grids'],len(log.splitlines()),binary])
    for r in records('XML-Reload-Files'):
        project = Path(r['project'])
        path = project/r['file']
        source = sha(Path('Bin')/path)
        result = sha(folders[project]/r['file'])
        added = 0
        if result!=r['current_sha256']:
            lines = (folders[project]/r['file']).read_bytes().splitlines(keepends=True)
            marker = b'<ContinuousCable Type="bool" PType="257" IoType="17">0</ContinuousCable>'
            old = [line for line in lines if line.strip()!=marker]
            added = len(lines)-len(old)
            assert hashlib.sha256(b''.join(old)).hexdigest()==r['current_sha256'],path
        hashes.append([path.as_posix(),added,source,r['input_sha256'],result,r['current_sha256'],
                       source==r['input_sha256'],result==r['current_sha256']])
    assert len(hashes)==228 and sum(r[1] for r in hashes)==494 and all(r[-2] for r in hashes)
    prior_changes = {(r['file'],r['xpath']): r['current'] for r in records('XML-Reload-Deltas')}
    disputed = {(r['project'],r['xpath']):r for r in records('Disputed-Lineage')}
    assert len(disputed)==486
    values, summary, deltas = [],Counter(),[]
    paths = {}
    seen = set()
    for before,now in zip(records('Configuration-Decisions'),load('values'),strict=True):
        assert all(before[k]==now[k] for k in before if k not in ('full_profile','full_status'))
        key = now['project'],now['xpath']
        assert key not in seen
        seen.add(key)
        path = Path(key[0])
        if path not in paths:
            def parse(f):
                tree = etree.parse(str(f),etree.XMLParser(encoding='windows-1251',resolve_entities=False))
                return {tree.getpath(node):node.text for node in tree.iter() if node.text and not len(node)}
            paths[path] = parse(Path('Bin')/path),parse(folders[path.parent]/path.name)
        original,saved = [float(t[key[1]].replace(',','.')) for t in paths[path]]
        prior = float(prior_changes.get(key,before['full_profile']))
        status = 'equal' if original==saved else 'changed'
        assert saved==float(now['full_profile']) and status==now['full_status']
        assert original==float(now['repaired']),key
        assert (now['action']=='review')==(key in disputed)
        summary[now['action'],status]+=1
        values.append([*key,now['action'],original,prior,saved,status,disputed.get(key,{}).get('id','')])
        if saved!=prior or original!=saved:
            deltas.append(values[-1])
    assert len(seen)==21770
    fields='file xpath action input previous_release current_release status disputed_id'
    save('Values',fields,values,True)
    save('Differences',fields,deltas)
    save('Projects','project exit equal changed unavailable invalid_cable_grids log_lines console_sha256',logrows)
    save('Files','file added_disabled_cable input previous_input saved previous_saved same_input same_saved',hashes)
    print(summary,'same input/output',sum(r[-2] for r in hashes),sum(r[-1] for r in hashes),
          'new differences',sum(r[4]!=r[5] for r in values))


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    base = Path(sys.argv[1]).resolve()
    if sys.argv[2]!='--readback':
        run(base,Path(sys.argv[2]).resolve())
    export(base)
    if sys.argv[2]!='--readback':
        state_replay(base)
