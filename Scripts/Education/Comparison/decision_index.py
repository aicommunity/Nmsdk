"""Join the frozen transition ledger with decisions and accompanying tests and notes."""
from parallel_parents import read,git,write,lab,Counter,defaultdict,repos
import re

def alternatives():
    decisions=read('Alternative-Fixes')
    lookup={a['commit']:a for a in decisions}
    owners={}
    evidence=[]
    summaries=[]
    # Gitlinks can make a submodule commit readable in the root store too.
    # Attribute it to the submodule whose object graph contains it.
    for repo in ['Rdk','Nmsdk-Bin','Nmsdk-PulseLib','Nmsdk']:
        db=lab/(repo+'.git')
        ids=[c for c in lookup if c not in owners]
        reply=git(db,'cat-file','--batch-check=%(objectname) %(objecttype)',stdin='\n'.join(ids)+'\n').splitlines()
        assert len(reply)==len(ids)
        for key,row in zip(ids,reply):
            sha,kind=row.split()
            if kind=='missing':continue
            assert kind=='commit' and sha.startswith(key)
            owners[key]=(repo,sha)
            ps=git(db,'show','-s','--format=%P',sha).split()
            # For an initial import compare with the empty tree. Index
            # zero and an empty parent distinguish it from a normal edit.
            for i,parent in (enumerate(ps,1) if ps else [(0,'')]):
                revision=[parent,sha] if parent else ['--root',sha]
                data=git(db,'diff-tree','--no-commit-id','--no-renames','--name-status','-r','-z',*revision).split('\0')
                assert data.pop()=='' and len(data)%2==0
                counts=Counter()
                for change,path in zip(data[::2],data[1::2]):
                    if re.search(r'(?i)(^|/)(docs?|documentation)(/|$)|\.(md|rst|adoc|pdf|docx?)$|(^|/)readme',path):
                        category='document'
                    elif re.search(r'(?i)(^|/)(tests?|unittests?|autotests?)(/|$)|(^|/)(test[_A-Z]|[^/]+_test\.)',path):
                        category='test-path'
                    else:category='other'
                    counts[category]+=1
                    if category!='other':evidence.append([repo,key,i,parent,category,change,path])
                summaries.append([repo,key,sha,i,parent,*[counts[c] for c in ('document','test-path','other')],lookup[key]['issue']])
    assert len(owners)==len(lookup)
    write('Companion-Changes','repository key commit parent_index parent documents test_paths other_paths issue',summaries)
    write('Companion-Files','repository key parent_index parent category change file',evidence)
    print(len(lookup),len(summaries),len(evidence),Counter(r[4] for r in evidence))
    return {(repo,sha):lookup[k] for k,(repo,sha) in owners.items()}

def join():
    choices=alternatives()
    origins={x['commit']:x['tree_family'] for x in read('Archive-Identity')}
    context={(x['repository'],x['commit'],x['file']):x for x in read('Context-Review')}
    assessment={(x['repository'],x['commit'],x['file']):x for x in read('File-Assessment')}
    source=defaultdict(list)
    for r in read('File-History'):
        if r['relative_to_base']=='parallel':source[r['repository'],r['sha'],r['path']].append(r)
    parents=defaultdict(list)
    for r in read('Parent-Comparison'):parents[r['repository'],r['commit'],r['path']].append(r)
    assert source.keys()==parents.keys()==assessment.keys() and context.keys()<=source.keys()
    rows=[]
    for key,items in sorted(source.items()):
        repo,sha,path=key
        first=items[0]
        ps=parents[key]
        assert [x['parent'] for x in sorted(ps,key=lambda x:int(x['parent_index']))]==first['parents'].split()
        assert {x['new_blob'] for x in items}=={p['result_blob'] for p in ps}
        family=origins[sha] if repo=='Nmsdk' else repo
        alt=choices.get((family,sha))
        ctx=context.get(key)
        if ctx:
            scope,reason=ctx['scope'],ctx['decision']
        else:
            assert alt and not assessment[key]['assessment'].startswith(('context:','merge:'))
            scope,reason='alternative',alt['decision']
        if path=='Core/NPulseSynapse.cpp' and sha.startswith('5adbd00115'):
            reason='Пересчитывать обе постоянные при Reset и обновлять коэффициент при изменении свойства без пересборки. См. Timing-RU.md.'
        # The fix may apply to another path of this commit. Do not equate
        # a companion change with an independent alternative fix.
        rows.append([repo,sha,path,len(items),len(ps),scope,family,alt['commit'] if alt else '',
                     ' '.join(sorted(set(x['change_id'] for x in items))),reason])
    assert len(rows)==2421 and sum(r[3] for r in rows)==2444 and sum(r[4] for r in rows)==3592
    write('Decision-Index','repository commit path history_rows parents scope tree_family related_key change_ids reason',rows)
    print(len(rows),Counter(r[5] for r in rows))

if __name__=='__main__':join()
