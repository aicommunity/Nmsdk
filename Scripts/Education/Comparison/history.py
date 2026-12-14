"""Read existing stores with lazy fetching disabled. Only .lab/history receives refs."""
import csv, json, os, re, subprocess as sp
from pathlib import Path
from collections import defaultdict, Counter

out=Path('Docs/Audit/Branch-History')
lab=Path('.lab/history')
out.mkdir(exist_ok=True,parents=True)
lab.mkdir(exist_ok=True,parents=True)
repos={'Nmsdk':('.', '939a35b4ad','9c0829a721'), 'Rdk':('Rdk','f0d6078d0a','29a574885d'),
       'Nmsdk-Bin':('Bin','b2b398787','0afa9b4f5'),'Nmsdk-PulseLib':('Libraries/Nmsdk-PulseLib','0d5f11094','50e3814')}
def git(p,*a,stdin='',check=True):
    cmd=['git','--no-optional-locks','--no-lazy-fetch','-c','core.quotepath=false','-C',str(p),*a]
    r=sp.run(cmd,input=stdin.encode(),capture_output=True,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'never'})
    if r.returncode:
        print(p,a[0],r.stderr.decode(errors='replace')[-350:],flush=True)
        if check:raise RuntimeError(a[0])
    return r.stdout.decode(errors='replace')
def write(name,header,rows):
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)

def collect():
    paths=set([Path.cwd(),Path('C:/Projects/Nmsdk'),Path('C:/Projects/Nmsdk-autoPreset')])
    for item in git('.','worktree','list','--porcelain').splitlines():
        if item.startswith('worktree '):paths.add(Path(item[9:]))
    for par in Path('C:/Projects').glob('nmsdk-*'):
        for sub in [par,*par.glob('*'),*par.glob('*/*')]:
            if (sub/'.git').exists() and (sub/'.gitmodules').exists():paths.add(sub)
    archives=Path.home()/'nmsdk-archive-migration-20261114/repositories-complete.json'
    old=json.loads(archives.read_text(encoding='utf-8-sig'))['repositories'] if archives.exists() else []
    links=defaultdict(set)
    coverage=[]
    for name,(sub,before,after) in repos.items():
        dest=lab/(name+'.git')
        if not dest.exists():git('.','init','--bare',str(dest))
        stores=set()
        for p in paths:
            if (p/sub/'.git').exists():
                s=git(p/sub,'rev-parse','--path-format=absolute','--git-common-dir',check=False).strip()
                if s:stores.add(Path(s))
        if sub=='.':stores.update(Path('C:/Projects/NmsdkGitCache').glob('root*.git'))
        for p in (Path.home()/'.codex/worktrees').glob('*/gitdb/'+sub.replace('/','_')+'.git'):stores.add(p)
        refs=[]
        for rec in old:
            d=Path(rec['common_dir'])
            if not (re.search(r'[/\\:]'+re.escape(name)+r'\.git\b',rec['remotes'],re.I) or d.as_posix().lower().endswith('/modules/'+sub.lower())):continue
            if (d/'objects').exists():stores.add(d)
            for x in rec['refs'].splitlines():
                ref,h,*_=x.split()
                refs.append(('archive/'+d.as_posix(),ref,h))
        for d in sorted(stores):
            for x in git(d,'-c','safe.directory='+d.absolute().as_posix(),'for-each-ref','--format=%(refname) %(objectname)',check=False).splitlines():
                refs.append((d.as_posix(),*x.split()))
            for h in set(git(d,'-c','safe.directory='+d.absolute().as_posix(),'reflog','show','--all','--format=%H',check=False).splitlines()):
                refs.append((d.as_posix(),'reflog',h))
        (dest/'objects/info/alternates').write_text(''.join((d/'objects').absolute().as_posix()+'\n' for d in sorted(stores)),encoding='utf-8',newline='\n')
        url='https://github.com/aicommunity/'+name+'.git'
        ads=git(dest,'ls-remote','--heads','--tags',url,check=False)
        if not ads: coverage.append([name,url,'','','remote unavailable'])
        for x in ads.splitlines():
            h,ref=x.split();refs.append((url,ref,h))
        for h in links[sub]:refs.append(('Nmsdk','gitlink',h))
        ids=sorted(set(h for _,_,h in refs))
        def known():
            return {x.split()[0] for x in git(dest,'cat-file','--batch-check=%(objectname) %(objecttype)',stdin='\n'.join(ids)+'\n').splitlines() if not x.endswith(' missing')}
        have=known()
        if any(s==url and h not in have for s,_,h in refs):
            git(dest,'-c','pack.threads=2','fetch','--no-write-fetch-head','--no-auto-maintenance','--filter=blob:none',url,'+refs/heads/*:refs/audit/remote/*',check=False)
            have=known()
        git(dest,'update-ref','--stdin',stdin=''.join('update refs/audit/objects/'+h+' '+h+'\n' for h in sorted(have)))
        coverage.extend([name,s,ref,h,'available' if h in have else 'missing'] for s,ref,h in sorted(set(refs)))
        local_sources=sorted({r[1] for r in coverage if re.search(r'[A-Za-z]:/',r[1])})
        source_ids={path:f'Local source {i:03d}' for i,path in enumerate(local_sources,1)}
        with (lab/'Repository-Locations.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            outcsv=csv.writer(stream)
            outcsv.writerow(['source','path'])
            outcsv.writerows((v,k) for k,v in source_ids.items())
        rows=[[name,source_ids.get(source,source),ref,h,status] for name,source,ref,h,status in coverage]
        write('Repository-Coverage','repository source ref sha status',rows)
        print(name,len(stores),len(refs),len(have),'unavailable',len(ids)-len(have),flush=True)
        if sub=='.':
            raw=git(dest,'log','--all','-m','--full-history','--raw','--no-abbrev','--no-renames','--format=','--',*[r[0] for r in list(repos.values())[1:]])
            for x in raw.splitlines():
                if x.startswith(':') and x.split()[1]=='160000':links[x.split('\t')[-1]].add(x.split()[3])
if __name__=='__main__':collect()
