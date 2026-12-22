"""Separate verified admissions from test release. Failed or absent children get no panel."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import (allocate,manifest,groups,variants,code,read,
    require,sha,write,guard_panel,panel,HOSTS,CURRENT,PRIOR)
from TimeLearner.limits.cycle_fit import decision


def collect(folder):
    batch={}
    for s,a in read(Path('tasks.json')):
        for mode in variants(a):
            k=s['name']+a+'-'+mode
            lock=Path(k+'.frozen')
            if lock.exists():
                proof=decision(s,a,mode)
                require(proof==read(lock),'changed freeze '+k)
                batch[k]=dict(seal=sha(lock),proof=proof)
    write(folder,batch)
    print('locks',len(batch))


def release(root,prior_path,digest,node,batch,dest):
    require(digest==sha(root/'lock.json'),'changed protocol')
    lock=read(root/'lock.json')
    require(lock['files']==manifest(root) and lock['old']==sha(prior_path/'lock.json') and
            lock['binary']==CURRENT and lock['previous']==PRIOR and
            lock['allocator']==sha(Path(__file__).with_name('cycle_allocate.py')),'register')
    series=allocate(prior_path,read(root/'sealed/seed.json'))
    assigned={}
    for i,(s,h) in enumerate(series):
        require(read(root/'sealed'/(s['name']+'.json'))==[s,h],'allocation')
        for a in groups(i):
            if s['nodes'][a]==node:
                for v in variants(a):
                    assigned[s['name']+a+'-'+v]=(s,a,v,h)
    result={}
    for k,row in read(batch).items():
        s,a,v,h=assigned[k]
        d=row['proof']
        require((d['arm'],d['procedure'],d['target'])==(v,a,s['name']),'bad assignment')
        if d['state']!='model':
            continue
        require(d['node']==node and d['binary']==(PRIOR if v=='previous' else CURRENT)
                and d['model'] and d['graph'] and d['signal'] and d['files'] and d['theta']>0,
                'incomplete admission')
        pkt=read(root/'sealed'/(k+'.closed'))
        require(pkt==dict(inputs=panel(h,a[1]),seed=h['seed']),'test mutation')
        guard_panel(s,a,pkt)
        result[k]=dict(packet=pkt,seal=row['seal'],graph=d['graph'],identity=code(pkt))
    write(dest,result)
    print('released',len(result),'digest',sha(dest))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--root',type=Path)
    p.add_argument('--prior',type=Path)
    p.add_argument('--digest')
    p.add_argument('--node',type=int,choices=HOSTS)
    p.add_argument('--claims',type=Path)
    args=p.parse_args()
    if args.root:
        release(args.root,args.prior,args.digest,args.node,args.claims,args.output)
    else:
        collect(args.output)
