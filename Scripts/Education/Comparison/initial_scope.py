"""Check every file in the first education delivery, using its own commit time."""
from parallel_parents import git, lab, repos, read, write, sp, defaultdict, Counter, zero
from datetime import datetime
import os


def targets(name):
    folder,base,end=repos[name]
    if folder!='.':
        pinned=git('.', 'rev-parse',repos['Nmsdk'][2]+':'+folder).strip()
        assert pinned.startswith('70a7b3720' if folder=='Bin' else end)
        end=pinned
    result={}
    for sha in git(folder,'rev-list','--reverse',base+'..'+end).split():
        stamp=git(folder,'show','-s','--format=%cI',sha).strip()
        changes=git(folder,'diff-tree','--no-commit-id','--no-renames','--raw','-r','--no-abbrev',sha+'^',sha)
        for line in changes.splitlines():
            meta,path=line.split('\t',1)
            _,mode,before,after,change=meta.split()
            assert path not in result and change in ('A','M')
            kind='gitlink' if mode=='160000' else change
            result[path]=(sha,stamp,kind,before,after)
    assert set(result)==set(git(folder,'diff','--name-only','--no-renames',base,end).splitlines())
    return result


def transitions(db):
    args=['git','--no-optional-locks','--no-lazy-fetch','-c','core.quotepath=false','-C',str(db),
          'log','--all','--full-history','-m','--no-renames','--raw','--no-abbrev','--format=!%H %ct']
    with sp.Popen(args,stdout=sp.PIPE,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'}) as proc:
        for line in proc.stdout:
            if line.startswith(b'!'):
                sha,t=line[1:].split()
                sha,t=sha.decode(),int(t)
            elif line.startswith(b':'):
                meta,path=line.rstrip(b'\r\n').split(b'\t',1)
                _,_,a,b,_=meta.decode().split()
                yield sha,t,path.decode('utf-8','surrogateescape'),a,b
        assert proc.wait()==0


def main():
    audit=[]
    aliases=set()
    pins=defaultdict(set)
    owners={r[0]:k for k,r in repos.items()}
    coverage={(r['repository'],r['sha']):r['status'] for f in ('Repository-Coverage','Rechecked-Links')
              for r in read(f) if r['ref']=='gitlink'}
    history=defaultdict(set)
    for r in read('File-History'):
        history[r['repository'],r['path']].add(r['sha'])
    for name in repos:
        db=lab/(name+'.git')
        target=targets(name)
        limits={p:int(datetime.fromisoformat(r[1]).timestamp()) for p,r in target.items()}
        wanted=defaultdict(set)
        for p,(_,_,kind,a,b) in target.items():
            if kind!='gitlink':
                if a!=zero:wanted[a].add((p,'before'))
                wanted[b].add((p,'after'))
        prior=defaultdict(set)
        for sha,t,path,a,b in transitions(db):
            if t<limits.get(path,0):
                prior[path].add(sha)
                if target[path][2]=='gitlink':
                    for version in (a,b):
                        if version!=zero:pins[owners[path],version].add(sha)
            if b in wanted:
                for p,side in wanted[b]:
                    if path!=p and t<limits[p]:
                        aliases.add((name,p,side,b,path,sha))
        for p,(sha,stamp,kind,before,after) in sorted(target.items()):
            old=history[name,p]
            if kind=='gitlink':
                old={h for k,v in pins.items() if k[0]==owners[p] and k in coverage for h in v}
            matches={q[4] for q in aliases if q[:2]==(name,p)}
            audit.append([name,p,sha,stamp,kind,before,after,len(prior[p]),len(old),
                          len(matches),' '.join(sorted(prior[p]-old)),' '.join(sorted(old-prior[p]))])
        print(name,len(target),sum(len(s) for s in prior.values()),len(aliases),flush=True)
    assert len(audit)==223 and all(not r[-2] and not r[-1] for r in audit)
    assert all(history[name,other] for name,_,_,_,other,_ in aliases)
    assert set(pins)<=set(coverage)
    statuses={}
    for repo in sorted({k[0] for k in pins}):
        ids=sorted(h for n,h in pins if n==repo)
        result=git(lab/(repo+'.git'),'cat-file','--batch-check=%(objectname) %(objecttype)',
                   stdin=''.join(h+'\n' for h in ids)).splitlines()
        for h,row in zip(ids,result,strict=True):
            actual,kind=row.split()
            assert actual==h and kind in ('commit','missing')
            statuses[repo,h]=kind
    write('Initial-Pins','repository sha coverage object_type transitions carriers',
          [[n,h,coverage[n,h],statuses[n,h],len(v),' '.join(sorted(v))] for (n,h),v in sorted(pins.items())])
    print(Counter((k[0],v) for k,v in statuses.items()))
    write('Initial-Scope','repository file commit cutoff kind before after prior_commits indexed_commits other_paths missing extra',audit)
    write('Initial-Copies','repository file side blob other_path commit',sorted(aliases))
    print(Counter(r[4] for r in audit),sum(bool(r[-2]) for r in audit),sum(bool(r[-1]) for r in audit))


if __name__=='__main__':
    main()
