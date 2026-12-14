"""Reconcile the initial scope with Git and cross-check decisions against individual cases."""
from collections import Counter
import subprocess
from release_scalar_audit import records, audit


def git(repo,*args):
    return subprocess.check_output(['git','-C',repo,*args]).decode('utf-8')


def verify():
    scope = records('Initial-Scope')
    tracked = {('Nmsdk','.'):('939a35b4ad','9c0829a721')}
    for r in scope:
        if r['kind']=='gitlink':
            path = r['file']
            tracked[('Nmsdk-Bin' if path=='Bin' else path.split('/')[-1],path)] = r['before'],r['after']
    assert len(tracked)==4
    verified = {}
    for (name,repo),(old,new) in tracked.items():
        changes = git(repo,'diff','--raw','--no-abbrev','--no-renames','-z',old,new).split('\0')
        assert changes.pop()==''
        commits = {}
        for header,path in zip(changes[::2],changes[1::2],strict=True):
            _,mode,before,after,status = header.split()
            r, = [item for item in scope if item['repository']==name and item['file']==path]
            assert (r['before'],r['after'],r['kind'])==(before,after,'gitlink' if mode=='160000' else status)
            commit = r['commit']
            if commit not in commits:
                cutoff = git(repo,'show','-s','--format=%cI',commit).strip()
                changed = git(repo,'diff','--name-only','-z',commit+'^',commit).split('\0')
                commits[commit] = cutoff,changed
            assert path in commits[commit][1] and r['cutoff']==commits[commit][0]
            assert not r['missing'] and not r['extra']
            verified[name,path] = r
    assert len(verified)==len(scope)==223
    print('Git',Counter(r['kind'] for r in scope))
    def key(r):
        return r['repository'],r.get('sha',r.get('commit')),r['path']
    history = Counter(key(r) for r in records('File-History') if r['relative_to_base']=='parallel')
    parents = Counter(key(r) for r in records('Parent-Comparison'))
    decisions = records('Decision-Index')
    evidence = records('Decision-Evidence')
    assert len(decisions)==len(evidence)==len(history)==2421
    assert set(history)==set(parents)==set(map(key,decisions))==set(map(key,evidence))
    for r in decisions:
        assert history[key(r)]==int(r['history_rows']) and parents[key(r)]==int(r['parents'])
        assert r['reason']
    assert all(r['finding'] and (audit/r['report']).is_file() for r in evidence)
    print('History',history.total(),parents.total(),len(decisions))

    coverage = records('Alternative-Coverage')
    fixes = records('Alternative-Fixes')
    ids = {r['commit'] for r in fixes}
    assert ids=={r['commit'] for r in coverage}=={r['commit'] for r in records('Alternative-Sources')}
    assert len(fixes)==len(coverage)==len(ids)==46
    assert all(r['decision'] and r['argument'] for r in fixes)
    cases = records('Alternative-Cases')
    assert {r['commit'] for r in cases}=={r['commit'] for r in coverage if r['kind']!='compile'}
    for r in coverage:
        assert (audit/r['evidence']).is_file()
        if r['kind']=='compile':
            continue
        group = [c for c in cases if r['commit']==c['commit']]
        assert len(group)==int(r['common_cases'])==int(r['selected_pass'])
        for col in ('base_pass','alternative_pass','current_pass','selected_pass'):
            assert all(c[col] in ('0','1') for c in group)
            assert sum(int(c[col]) for c in group)==int(r[col])
    shape = records('Shape-Sources')
    assert any(r['variant']=='parallel' and r['errors']=='C2275' for r in shape)
    vector = records('Vector-Tests')
    assert {r['version'] for r in vector if r['result']=='C2039'}=={'before','current'}
    for group,column,label,count in [(vector,'version','final',12),(records('Shape-Control'),'variant','selected',36)]:
        assert [r['result'] for r in group if r[column]==label]==['pass']*count
    print('Alternatives',len(cases),Counter(r['kind'] for r in coverage))


def verify_release():
    import csv
    import gzip
    projects = records('Scalar-Release-Projects')
    assert len(projects)==76 and all(r['exit']=='0' and r['unavailable']=='0' for r in projects)
    assert sum(len(r['invalid_cable_grids'].split()) for r in projects)==5
    assert {r['console_sha256'] for r in projects}=={r['console_sha256'] for r in records('Limit-Replay')}
    files = records('Scalar-Release-Files')
    assert len(files)==228 and all(r['input']==r['previous_input'] for r in files)
    assert sum(int(r['added_disabled_cable']) for r in files)==494
    assert sum(r['saved']!=r['previous_saved'] for r in files)==44
    states = records('Scalar-Release-States')
    assert len(states)==6 and all(r['without_state']==r['with_state'] and r['log_lines']=='0' for r in states)
    with gzip.open(audit/'Scalar-Release-Values.csv.gz','rt',encoding='utf-8-sig',newline='') as stream:
        values = list(csv.DictReader(stream))
    assert len(values)==21770
    assert len({(r['file'],r['xpath']) for r in values})==len(values)
    disputed = {(r['project'],r['xpath']):r['id'] for r in records('Disputed-Lineage')}
    assert len(disputed)==486
    for r,old in zip(values,records('Configuration-Decisions'),strict=True):
        k = r['file'],r['xpath']
        assert k==(old['project'],old['xpath']) and r['action']==old['action']
        assert r['disputed_id']==disputed.get(k,'')
        assert float(r['input'])==float(old['repaired'])
        assert r['previous_release']==r['current_release']
        assert (r['status']=='equal')==(r['input']==r['current_release'])
    changed = [r for r in values if r['status']=='changed']
    assert changed==records('Scalar-Release-Differences')
    assert Counter((r['action'],r['xpath'].split('/')[-1]) for r in changed)=={
        ('restore','Voltage'):6,('restore','Frequency'):6,('review','Delay'):118,
        ('review','PatternDuration'):2,('review','Frequency'):2}
    print('Release',len(values),len(changed),len(disputed))


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    verify()
    verify_release()
