"""Verify the frozen parallel file ledger and join each decision to its evidence."""
from parallel_parents import read, write, blobs, git, lab, out, zero, objects, Counter, defaultdict
from difflib import SequenceMatcher
import re


def key(r):
    return r['repository'],r.get('sha',r.get('commit')),r['path']


def validate_git(repo, group):
    db=lab/(repo+'.git')
    commits=sorted({p['commit'] for p in group})
    raw=git(db,'log','--no-walk=unsorted','--format=%H %P','--stdin',stdin='\n'.join(commits)+'\n')
    parents={s.split()[0]:s.split()[1:] for s in raw.splitlines()}
    assert set(commits)==parents.keys()
    versions=objects(db,[p[side]+':'+p['path'] for p in group for side in ('commit','parent')])
    # Establish absence of deleted files within an available enclosing tree.
    missing={q for q,v in versions.items() if v.endswith(' missing')}
    while missing:
        above={q.rsplit('/',1)[0] if '/' in q else q.partition(':')[0]+'^{tree}' for q in missing}
        trees=objects(db,above)
        assert all(v.endswith((' tree',' missing')) for v in trees.values())
        missing={q for q,v in trees.items() if v.endswith(' missing')}
        assert not any(q.endswith('^{tree}') for q in missing)
    for p in group:
        assert parents[p['commit']][int(p['parent_index'])-1]==p['parent']
        for side,field in [('parent','parent_blob'),('commit','result_blob')]:
            q=p[side]+':'+p['path']
            if p[field]==zero:
                assert versions[q].endswith(' missing')
            else:
                assert versions[q]==p[field]+' blob'
    return parents


def code(lines):
    return [s.split(b'//')[0].strip() for s in lines if s.split(b'//')[0].strip()]


def delta(a,b):
    return [s for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()
            if tag!='equal' for s in ([b'-'+x for x in a[i:j]]+[b'+'+x for x in b[k:l]])]


def review_rdk(h,a,b):
    before,after=code(a),code(b)
    change=delta(before,after)
    if h=='003e926b92':
        assert [x.rstrip() for x in a]==[x.rstrip() for x in b]
        return 'whitespace'
    if h=='474947045e':
        assert set(change)=={b'-};',b'+}'}
        return 'method-terminators'
    if h=='517a1247ee':
        assert len(change)==10 and [s.replace(b'::UCalcState::',b'::') for s in before]==after
        return 'enum-qualification'
    if h=='5b9e42430a':
        assert all(any(name in line for name in (b'Application',b'BroadcastersList',b'return;',b'}')) for line in change)
        return 'shared-pointers'
    if h=='8d2650dc5b':
        assert all(x in [b'+{',b'+}'] or x.startswith(b'-GetCore()->GetLogger(') for x in change)
        return 'log-reset'
    if h=='ec8d0cd925':
        assert len(change)==9 and all(x.startswith(b'+') for x in change)
        assert any(b'UEngineControl::GetEnvironment(' in line for line in change)
        return 'environment-getter'
    return {'460e2f3ce9':'step-completion','4ddc162f4c':'matrix-assignment'}[h]


def run():
    decisions=read('Decision-Index')
    edges=defaultdict(list)
    by_repo=defaultdict(list)
    for p in read('Parent-Comparison'):
        edges[key(p)].append(p)
        by_repo[p['repository']].append(p)
    assert len(decisions)==len(edges)==len(set(map(key,decisions)))==2421
    assert set(edges)==set(map(key,decisions))
    assert sum(map(len,edges.values()))==3592
    for repo,group in by_repo.items():
        parents=validate_git(repo,group)
        for sha,path in {(p['commit'],p['path']) for p in group}:
            assert len(parents[sha])==len(edges[repo,sha,path])
    direct={(r['repo'],r['commit'],r['file']):r for r in read('Direct-Source')}
    pulse={(r['commit'],r['path'],r['parent']):r for r in read('Pulse-Review')}
    merges={key(r):r for r in read('Merge-Order')}
    other={(r['commit'],r['path']):r for r in read('Secondary-Nmsdk')}
    configs=Counter((r['commit'],r['old_path']) for r in read('Bin-Blob-Review'))
    evidence={r['commit']:r['evidence'] for r in read('Alternative-Coverage')}
    sources={(r['repository'],r['sha'],r['path'],r['parent'],r['parent_blob'],r['alternative_blob']) for r in read('Alternative-Sources')}
    assert len(evidence)==46 and all((out/n).is_file() for n in evidence.values())
    data={}
    for repo in ('Rdk','Nmsdk'):
        data[repo]=blobs(lab/(repo+'.git'),[p[n] for r in decisions if r['repository']==repo and
                        (r['scope'].startswith('console') or r['scope'] in ('review','alternative'))
                        for p in edges[key(r)] for n in ('parent_blob','result_blob')])
    result=[]
    diffs={}
    for r in decisions:
        repo,sha,path=k=key(r)
        scope,h=r['scope'],sha[:10]
        ps=edges[k]
        p=ps[0]
        equal=[x['parent_index'] for x in ps if x['parent_blob']==x['result_blob']]
        assert bool(equal)==(scope=='inherited')
        assert len(ps)==int(r['parents'])
        ref=r['related_key']
        test=evidence[ref] if ref else ''
        if repo=='Nmsdk-Bin':
            assert (repo,sha,path,p['parent'],p['parent_blob'],p['result_blob']) in sources
        if repo=='Nmsdk-PulseLib':
            for e in ps:
                q=pulse[sha,path,e['parent']]
                assert (q['before'],q['after'])==(e['parent_blob'],e['result_blob'])
                assert (out/q['report']).is_file()
        if k in direct:
            group,note,report='direct',direct[k]['review'],'Direct-Source.csv'
        elif equal:
            group,note,report='inherited','parent '+' '.join(equal),'Parent-Comparison.csv'
        elif scope=='merge':
            q=merges[k]
            assert [q['first'],q['second']]==[e['parent'] for e in ps]
            group,note,report='merge',q['resolution'],'Merge-Order.csv'
        elif repo=='Nmsdk-Bin':
            assert configs[sha,path] and test
            group,note,report='configuration',str(configs[sha,path])+' candidates','Bin-Blob-Review.csv'
        elif repo=='Nmsdk-PulseLib':
            group,note,report='component',q['decision'],q['report']
        elif repo=='Rdk':
            if scope=='alternative':
                assert (repo,sha,path,p['parent'],p['parent_blob'],p['result_blob']) in sources
                group,note,report='rdk-alternative',ref,'Alternative-Sources.csv'
            else:
                a,b=[data[repo][p[n]] for n in ('parent_blob','result_blob')]
                group,note,report='rdk-context',review_rdk(h,a,b),'Context-Review.csv'
        elif (sha,path) in other:
            q=other[sha,path]
            assert (q['before'],q['after'])==(p['parent_blob'],p['result_blob'])
            group,note,report='secondary',q['finding'],'Secondary-Nmsdk.csv'
        else:
            assert repo=='Nmsdk'
            a,b=[data[repo][p[n]] for n in ('parent_blob','result_blob')]
            changes=delta(a,b)
            diffs[h]=changes
            if scope=='alternative':
                marker={'b0a31b889c':b'Test_PulseLib_ConfigDialect.cpp','da4f2b9ef6':b'Test_MatrixNodeTextFormat.cpp'}[h]
                assert any(marker in x for x in changes) and test
                group,note,report='test-registration',marker.decode(),'Alternative-Sources.csv'
            else:
                assert scope.startswith('console')
                group,note,report='console',scope,'Context-Review.csv'
                if scope=='console-autosave':test=evidence['3bae74719e']
                if scope=='console-options':
                    note='inspect-model' if any(b'--inspect-model' in s for s in changes) else 'timelearner'
                    assert any(note.encode() in s for s in changes)
                if scope=='console-wait':report='Console-Duration-RU.md'
        assert (out/report).is_file()
        result.append([repo,sha,path,scope,len(ps),group,note,report,test])
    for first,*copies in [('01054cf097','3bae74719e','d8adc14eec'),('1b3e2d5186','acfd2c62cf'),('288573ef69','91377b79fe')]:
        assert all(diffs[first]==diffs[copy] for copy in copies)
    print(Counter(r[5] for r in result))
    write('Decision-Evidence','repository commit path scope parents group finding report related_test',result)


if __name__=='__main__':
    run()
