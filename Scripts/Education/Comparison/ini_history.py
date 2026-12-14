"""Audit UIniFile against the preserved Rdk history. No checkout or ref updates."""
from parallel_parents import git,lab,write,read,objects,blobs,zero,sp,csv
from pathlib import Path
import hashlib,sys
repo=lab/'Rdk.git'
file='Core/Utilities/UIniFile.h'
versions={'before':'74814e053ec4a740b25c8facf1fbc4b11f6d334c',
          'parallel':'c346ff7505468a3b099ab24994fad4438b26ef40',
          'current':'35c7ff975396cc925d923d143cd24843ac4db84b'}

def history(file=file,repository='Rdk'):
    repo=lab/(repository+'.git')
    heads=[r for r in read('Repository-Coverage') if r['repository']==repository and r['status']=='available']
    refs={}
    for r in sorted(heads,key=lambda s:('heads/' not in s['ref'],s['ref']=='reflog',s['ref'])):
        refs.setdefault(r['sha'],r['ref'])
    all_parents={}
    for line in git(repo,'rev-list','--topo-order','--parents','--all').splitlines():
        c,*parents=line.split()
        all_parents[c]=parents
        if c in refs:
            for a in parents:refs.setdefault(a,refs[c])
    # Get real parents from the commit, not the path-simplified graph.
    changes=git(repo,'log','--all','--full-history','--format=%H%x09%cI%x09%s','--',file).splitlines()
    parents={r.split()[0]:all_parents[r.split()[0]] for r in changes}
    assert parents,file
    names=objects(repo,[v+':'+file for c,p in parents.items() for v in [c,*p]])
    ids={k.split(':')[0]:v.split()[0] if not v.endswith(' missing') else zero for k,v in names.items()}
    text=blobs(repo,ids.values())
    records=[]
    for line in changes:
        c,date,subject=line.split('\t',2)
        content=text.get(ids[c],[])
        equivalent=[];inherited=[]
        for i,p in enumerate(parents[c],1):
            if ids[p]==ids[c]:inherited.append(str(i))
            elif text.get(ids[p])==content:equivalent.append(str(i))
        binary=b'\n'.join(content)
        if file!='Core/Utilities/UIniFile.h':
            role=('inherited' if inherited else 'same lines' if equivalent else
                  'absent' if not binary else 'test' if repository=='Nmsdk' else
                  'public vector access' if b'parsed(i)' in binary else 'historic stream')
            records.append([repository,file,c,date,refs.get(c,'audit object'),' '.join(parents[c]),
                ' '.join(ids[p] for p in parents[c]),ids[c],' '.join(inherited),' '.join(equivalent),role,subject])
            continue
        strategy='cached' if b'SectionCache' in binary else 'linear' if binary else 'absent'
        if inherited:role='inherited'
        elif equivalent:role='same lines'
        elif c==versions['parallel']:role='partial cache introduced'
        elif not parents[c]:role='original linear lookup and rename'
        else:role='linear lookup'
        records.append([c,date,refs.get(c,'audit object'),' '.join(parents[c]),' '.join(ids[p] for p in parents[c]),
            ids[c],' '.join(inherited),' '.join(equivalent),strategy,binary.count(b'substr(0,startname-1)'),role,subject])
    if file!='Core/Utilities/UIniFile.h':return records
    write('Ini-History','sha date witness parents parent_blobs blob inherited same_lines lookup truncated_names role subject',records)
    print(len(records),'versions')

def headers(base):
    for name,c in versions.items():
        dest=base/name
        dest.mkdir(exist_ok=True,parents=True)
        source=sp.check_output(['git','--no-lazy-fetch','-C',str('Rdk' if name=='current' else repo),'show',c+':'+file])
        (dest/'UIniFile.h').write_bytes(source)

def results(base):
    records=[]
    for name in ['before','parallel','current','final']:
        header=Path('Rdk')/file if name=='final' else base/name/'UIniFile.h'
        sha=hashlib.sha256(header.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        with (base/(name+'.csv')).open() as f:tests=list(csv.reader(f))
        assert len(tests)==(19 if name=='final' else 8)
        for i,(label,result) in enumerate(tests,1):
            records.append([name,versions.get(name,'work/nm-education'),sha,i,label,result])
        count=sum(result=='pass' for label,result in tests)
        assert count==dict(before=6,parallel=2,current=2,final=19)[name]
        print(name,count,len(tests))
    write('Ini-Tests','version source normalized_sha256 test_id test result',records)

if __name__=='__main__':
    base=Path(sys.argv[1])
    if '--prepare' in sys.argv:headers(base)
    elif '--results-only' in sys.argv:results(base)
    else:
        history()
        more=history('Core/Math/MUIOStream.h')
        for component in ('MVectorStream','MDMatrixResize'):
            more.extend(history('Tests/Unit/Math/Test_'+component+'.cpp','Nmsdk'))
        write('Vector-History','repository file sha date witness parents parent_blobs blob inherited same_lines role subject',more)
        print(len(more),'vector and matrix records')
        results(base)
