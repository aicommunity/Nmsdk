"""L09. Registered subgroup, selected by draw order before model fitting."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.series_test import checked,options,read,sha,write,require
from TimeLearner.limits import edges,sensitivity,history_probe
from TimeLearner.limits.transfer_trial import report

TESTS={'edge':(edges.evaluate,{}),'history':(history_probe.measure,dict(stage='independent')),
       'variation':(sensitivity.measure,dict(series='initial')),'step':(sensitivity.measure,dict(series='step'))}


def included(name):
    return name[:3] in ('L01','L02') and name[4]=='T'


def measure(name,tag,exe=None,loader=(),jobs=1):
    fn,kwargs=TESTS[tag]
    args=options(name,tag,exe,loader,frozen_grid=Path('grid')/name,**kwargs)
    args.jobs=jobs
    rows=list(fn(args))
    report(args,rows)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path)
    p.add_argument('exe',type=Path)
    p.add_argument('--loader',nargs=2,default=[])
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--modes',nargs='+',choices=list(TESTS),default=list(TESTS))
    a=p.parse_args()
    dispatch=read(a.release)
    for s,k in read(Path('tasks.json')):
        name=s['name']+k
        if not included(name) or name not in dispatch:
            continue
        checked(s,k,dispatch[name])
        for tag in a.modes:
            path=Path(name+'.'+tag+'.done')
            if path.exists():
                continue
            if tag in ('variation','step'):
                require(Path(name+'.grid.done').exists(),'grid not confirmed')
            start=time.time()
            rows=measure(name,tag,a.exe,a.loader,a.jobs)
            write(path,dict(model=sha(Path(name+'.frozen')),count=len(rows),wall=time.time()-start))
            print('verified',name,tag,len(rows),flush=True)
