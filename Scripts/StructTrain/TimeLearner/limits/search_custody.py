"""Audit training locally before making any independent packet available to its target."""
import argparse
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_fit import decision,sha,read,write,require,code,BINARY


def send(training,digest,folder):
    require(sha(training)==digest,'wrong teaching jobs')
    tasks=read(training)
    folder.mkdir(exist_ok=True,parents=True)
    pending={s['name']+a+'-'+mode:(s,a,mode) for s,a,arms in tasks for mode in arms}
    while pending:
        for name,(s,a,mode) in list(pending.items()):
            stamp=Path(name+'.frozen')
            if not stamp.exists() or time.time()-stamp.stat().st_mtime<2:
                continue
            d=decision(s,a,mode)
            require(d==read(stamp),'training replay')
            dest=folder/stamp.name
            if not dest.exists():
                tmp=dest.with_suffix('.partial')
                tmp.write_bytes(stamp.read_bytes())
                tmp.replace(dest)
            require(sha(stamp)==sha(dest),'changed copy')
            del pending[name]
        if pending:
            time.sleep(12)
    print('All teaching stamps checked',len(tasks))


def unlock(data,root,digest,dispatch):
    from TimeLearner.limits.search_release import authorize
    from TimeLearner.limits import search_allocate
    book=read(root/'lock.json')
    require(sha(root/'lock.json')==digest and book['binary']==BINARY and
            book['allocator']==sha(Path(search_allocate.__file__)),'allocator')
    design=read(root/'registration.json')
    groups={i:list(range(4*i-3,4*i+1)) for i in range(1,6)}
    dispatch.mkdir(exist_ok=True)
    while groups:
        for g,ids in list(groups.items()):
            paths=[]
            for i in ids:
                plan=design['assignments'][i-1]
                for a,modes in plan['arms'].items():
                    prefix=f"H{i:02}"+a+'-'
                    p=data/('n'+str(plan['nodes'][a]))
                    paths.extend(p/(prefix+m+'.frozen') for m in modes)
            if not all(p.is_file() for p in paths):
                continue
            for p in paths:
                if read(p)['state']=='blocked':
                    require(read(p.with_name(p.name.replace('h_fixed','h_base')))['state']!='model',
                            'ready parent')
            out=dispatch/f'b{g}'
            if not out.exists():
                authorize(data,root,digest,ids,out)
            digests={}
            packets={}
            for f in sorted(out.glob('n*/release.json')):
                d=read(f)
                for name,row in d.items():
                    s=name[:3]
                    require(row['identity']==code(row['packet']) and
                            packets.setdefault(s,row['identity'])==row['identity'],'inconsistent panel')
                digests[f.parent.name]=[sha(f.parent/'tasks.json'),sha(f)]
            require(set(digests)=={p.parent.name for p in paths},'unissued tasks')
            receipt=out/'issued.json'
            if not receipt.exists():
                tmp=out/'receipt.tmp'
                write(tmp,digests)
                tmp.replace(receipt)
            require(read(receipt)==digests,'wrong receipt')
            print('issued',g,len(paths),sha(receipt),flush=True)
            del groups[g]
        if groups:
            time.sleep(12)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['send','unlock'])
    p.add_argument('data',type=Path)
    p.add_argument('digest')
    p.add_argument('folder',type=Path)
    p.add_argument('--root',type=Path)
    a=p.parse_args()
    if a.action=='send':
        send(a.data,a.digest,a.folder)
    else:
        unlock(a.data,a.root,a.digest,a.folder)
