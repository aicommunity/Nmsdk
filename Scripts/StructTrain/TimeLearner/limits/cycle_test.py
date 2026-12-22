"""Evaluate admitted immutable models. Share identical graphs only within the same apparatus."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import shutil
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import CURRENT,PRIOR,code,read,sha,write,require
from TimeLearner.limits.cycle_fit import decision
from TimeLearner.limits.cycle_gate import guard_panel,panel,report
from TimeLearner.limits import stream_trial
from TimeLearner.limits.areas import inspect_grid
from TimeLearner.limits.labelled_reader import verify

HERE=Path(__file__).resolve().parent


def checked(k,r,plan):
    task,v=k.split('-')
    s,a=plan[task]
    p=Path(k+'.frozen')
    d=read(p)
    require(sha(p)==r['seal'] and decision(s,a,v)==d and d['state']=='model' and
            r['graph']==d['graph'] and code(r['packet'])==r['identity'],'unbound release')
    return d,guard_panel(s,a,r['packet'])


def flow_requested(k):
    return int(k[1:3])<=8 and k[4:6]=='T3'


def source_key(k,r,bind):
    # The same target and classification, exact physical graph, test
    # sequence, simulator version and registration must agree.
    return k[:6],r['identity'],r['graph'],bind['binary']


def measure(k,mode,pkt,binary,exe=None,loader=(),grid_loader=(),jobs=1):
    if mode=='grid':
        base=Path('grid')/k
        probes=base.with_name('probe-'+k)
        if exe:
            opts=['--loader',*loader] if loader else []
            system=['--loader',*grid_loader] if grid_loader else []
            if not base.exists():
                subprocess.run([sys.executable,'-B',HERE/'fixed_grid.py',k,base,
                                '--exe',Path('grid16').resolve(),*system],check=True)
            if not probes.exists():
                subprocess.run([sys.executable,'-B',HERE/'grid_probe.py',k,base,probes,
                                '--exe',exe,*opts],check=True)
        inspect_grid(Path(k),verify(Path(k)))
        return
    opt=argparse.Namespace(source=Path(k),output=Path(mode+'-'+k),binary_sha=binary,
                           jobs=jobs,exe=exe,loader=loader,modes=['mixed'],seconds=20,seed=pkt['seed'])
    rows=panel(opt,pkt['inputs']) if mode=='panel' else stream_trial.measure(opt)
    report(opt,rows)


def run(args):
    packets=read(args.release)
    require(sha(args.release)==args.digest and sha(args.current)==CURRENT and
            sha(args.prior)==PRIOR,'changed packet or program')
    plan={s['name']+a:(s,a) for s,a in read(Path('tasks.json'))}
    Path('grid').mkdir(exist_ok=True)
    bygraph={}
    for k,r in sorted(packets.items()):
        d,pkt=checked(k,r,plan)
        key=source_key(k,r,d)
        bygraph.setdefault(key,[]).append(k)
    def one(names):
        for mode in args.modes:
            if mode=='flow' and not flow_requested(names[0]):
                continue
            def stamp(k):
                return Path(k+'.'+mode+'.done')
            # A later release may add an identical graph to the set.
            native=[k for k in names if stamp(k).exists() and read(stamp(k))['source']==k]
            original=native[0] if native else names[0]
            r=packets[original]
            if not native:
                require(shutil.disk_usage('.').free>=10*1024**3,'free space')
                start=time.time()
                log=Path(original+'.'+mode+'.log')
                with log.open('xb') as f:
                    opts=['--loader',*args.loader] if args.loader else []
                    system=['--grid-loader',*args.grid_loader] if args.grid_loader else []
                    cmd=[sys.executable,'-B',Path(__file__),args.release,args.digest,args.current,args.prior,
                         '--single',original,mode,'--per',str(args.per),*opts,*system]
                    subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
                write(stamp(original),dict(source=original,identity=r['identity'],graph=r['graph'],
                     seal=r['seal'],wall=time.time()-start,start=start))
            for k in names:
                if not stamp(k).exists():
                    write(stamp(k),dict(source=original,identity=r['identity'],graph=r['graph'],
                          seal=packets[k]['seal'],wall=0.))
                saved=read(stamp(k))
                require(saved['source'] in names and saved['identity']==r['identity'] and
                        saved['graph']==r['graph'] and saved['seal']==packets[k]['seal'],'reused wrong result')
            print('recorded',mode,original,len(names),flush=True)
    failures=[]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending={pool.submit(one,names):names for names in bygraph.values()}
        for f in as_completed(pending):
            try:
                f.result()
            except Exception as e:
                failures.append(pending[f])
                print('inspect',pending[f],str(e),flush=True)
    require(not failures,'incomplete checks')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path)
    p.add_argument('digest')
    p.add_argument('current',type=Path)
    p.add_argument('prior',type=Path)
    p.add_argument('--loader',nargs=2,default=[])
    p.add_argument('--grid-loader',nargs=2,default=[])
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--per',type=int,default=1)
    p.add_argument('--modes',nargs='+',choices=['panel','grid','flow'],default=['panel','grid','flow'])
    p.add_argument('--single',nargs=2)
    a=p.parse_args()
    if a.single:
        k,m=a.single
        require(sha(a.release)==a.digest,'packet file')
        assignment={s['name']+x:(s,x) for s,x in read(Path('tasks.json'))}
        d,pkt=checked(k,read(a.release)[k],assignment)
        exe=a.current if d['binary']==CURRENT else a.prior
        require(sha(exe)==d['binary'],'wrong binary')
        measure(k,m,pkt,d['binary'],exe,a.loader,a.grid_loader,a.per)
    else:
        run(a)
