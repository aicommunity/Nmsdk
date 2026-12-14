"""Resolve each prior edit of a repaired path and check XML lineage separately."""
from parallel_parents import read, write, blobs, lab, out, defaultdict, Counter, csv, zero
from difflib import SequenceMatcher
import re


def code(rows):
    # Used only on the two reviewed Rdk files. Require the exact expected edits.
    data=re.sub(rb'/\*.*?\*/|//[^\n]*',b'',b'\n'.join(rows),flags=re.S)
    return [s.strip() for s in data.splitlines() if s.strip()]


def sources(targets):
    parents=defaultdict(list)
    for r in read('Parent-Comparison'):
        parents[r['repository'],r['commit'],r['path']].append(r)
    decisions=read('Decision-Index')
    direct=[r for r in decisions if (r['repository'],r['path']) in targets]
    checks={r['commit']:r['evidence'] for r in read('Alternative-Coverage')}
    result=[]
    for repo in ('Nmsdk','Nmsdk-PulseLib','Rdk'):
        group=[r for r in direct if r['repository']==repo]
        def edges(r):return parents[repo,r['commit'],r['path']]
        files=blobs(lab/(repo+'.git'),[p[n] for r in group for p in edges(r)
                                       for n in ('parent_blob','result_blob')])
        markers={'Nmsdk':[b'EducationTest',b'NMSDK_EDUCATION_TEST',b'Capture.h'],
                 'Nmsdk-PulseLib':[b'NArticleNeuron',b'Article2022']}.get(repo,[])
        for r in group:
            ps=edges(r)
            sha,path,scope=r['commit'],r['path'],r['scope']
            assert ps and len(ps)==int(r['parents'])
            objects={p[n] for p in ps for n in ('parent_blob','result_blob')}
            assert all(token not in b'\n'.join(files[h]) for token in markers for h in objects)
            matching=[p['parent_index'] for p in ps if p['parent_blob']==p['result_blob']]
            check=checks.get(r['related_key'],'')
            if check:assert (out/check).is_file()
            if matching:
                assert scope=='inherited'
                test='identical-parent'
            else:
                assert len(ps)==1 and ps[0]['result']=='single'
                p=ps[0]
                before,after=p['parent_blob'],p['result_blob']
                if scope=='snapshot':
                    is_main=path=='App/NeuroModeler/main.cpp'
                    revision=targets[repo,path]['before'] if is_main else '7ac66325c2c5a39805872ad179293d459856de2a'
                    assert objects=={zero,revision}
                    test=('restore-' if before==zero else 'remove-')+('main-baseline' if is_main else 'cmake-snapshot')
                elif scope=='alternative':
                    assert check
                    test='tested-alternative'
                elif repo=='Nmsdk':
                    test='gui-context'
                elif repo=='Nmsdk-PulseLib':
                    test='prototype-context'
                elif sha.startswith('460e2f3ce9'):
                    assert check=='Calculation-Completion.csv'
                    test='completion-event'
                else:
                    a,b=code(files[before]),code(files[after])
                    delta=[(a[i:j],b[k:l]) for op,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']
                    if sha.startswith('27ccbb4319'):
                        assert delta==[([b'Thread=boost::thread(boost::bind(&UEngineControlThread::Execute, boost::ref(*this)));'],
                                        [b'Thread=std::jthread(&UEngineControlThread::Execute, std::ref(*this));'])]
                        test='thread-construction'
                    else:
                        inc=[b'#include <type_traits>']
                        assert sha.startswith('9f2744cde2') and delta==[([],inc),(inc,[])]
                        test='include-position'
            assert r['reason']
            result.append([repo,path,sha,len(ps),' '.join(matching),test,r['related_key'],check,r['reason']])
    assert len(result)==len(direct)==153 and sum(r[3] for r in result)==215
    write('Direct-Source','repo file commit parents inherited_from review related_key evidence decision',result)
    print(Counter(r[5] for r in result))


def xml(targets):
    with (out.parent/'Numeric-Parameters-Integrity.csv').open(encoding='utf-8-sig') as stream:
        old=list(csv.DictReader(stream))
    def key(r):return r['project'],r['xpath']
    inputs={key(r):r for r in old}
    decisions=read('Configuration-Decisions')
    assert len(inputs)==len(old)==len(decisions)==21770
    files=defaultdict(list)
    for r in decisions:
        orig=inputs.pop(key(r))
        assert r['action']==orig['action']
        files[r['project']].append((orig['source'],r['action'],r['decision']))
    review=defaultdict(set)
    for r in read('Bin-Blob-Review'):
        review[r['candidate'],r['old_path']].add(r['commit'])
    paths=defaultdict(set)
    for r in read('Decision-Index'):
        if r['repository']=='Nmsdk-Bin':paths[r['path']].add(r['commit'])
    profiles={r['file']:r for r in read('XML-Reload-Profiles')}
    assert set(files)==set(profiles)
    result=[]
    for name,entries in sorted(files.items()):
        source,={r[0] for r in entries}
        actions=Counter(r[1] for r in entries)
        n=actions['restore']
        assert bool(n)==(('Nmsdk-Bin',name) in targets)
        assert not paths.get(name)
        related=review.get((name,source),set())
        assert related==paths.get(source,set()),(name,source)
        profile=profiles[name]
        equal,changed=[int(profile[k]) for k in ('equal_to_repair','changed_from_repair')]
        assert equal+changed==len(entries)==int(profile['values'])
        if not n:
            assert len(entries)==equal==1 and not related
        result.append([name,source,n,actions['review'],sum(r[2]=='retain XML, verify parent setting' for r in entries),
                       equal,changed,' '.join(sorted(related))])
    assert len(result)==152 and sum(bool(r[2]) for r in result)==144
    assert sum(bool(r[-1]) for r in result)==81
    assert [sum(r[i] for r in result) for i in range(2,7)]==[21284,486,110,21636,134]
    write('Direct-XML','file source restored reviewed check_parent equal_after_run changed_after_run parallel_at_source',result)
    print(Counter((bool(r[2]),bool(r[-1])) for r in result))


if __name__=='__main__':
    targets={(r['repository'],r['file']):r for r in read('Initial-Scope') if r['kind']=='M'}
    assert len(targets)==154
    sources(targets)
    xml(targets)
