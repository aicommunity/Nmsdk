"""L09. Only recognize released inputs with the original sealed graph."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import read,sha,write,require,BIN,RULE,controls
from TimeLearner.limits.series_gate import binding
from TimeLearner.limits.protocol import classify,score,YES,NO
from TimeLearner.limits import transfer_trial,stream_trial
from TimeLearner.limits.areas import inspect_grid

HERE=Path(__file__).resolve().parent


def checked(spec,a,packet):
    name=spec['name']+a
    require(packet['lock']==sha(Path(name+'.frozen')) and binding(spec,a)['state']=='model',
            'model not released')
    p=packet['panel']
    require(sha256(json.dumps(p,sort_keys=True,separators=(',',':')).encode()).hexdigest()==packet['sha'],
            'changed test copy')
    targets=p['inputs']
    require(len(targets)==(32 if a[1]=='E' else 41) and len({tuple(t) for t in targets})==len(targets),
            'number of controls')
    excluded=controls(spec['target'])|{tuple(t) for t in spec['cal']['T']}
    for i,x in enumerate(targets):
        d,y=classify(spec['target'],x,RULE[a[1]])
        require(tuple(x) not in excluded and y==(NO if i<32 else YES) and
                ((i>=32 and 2<=d<=10) or (16<=i<32 and d>40) or
                 (i<16 and (2<=d<=10 if a[1]=='E' else 30<=d<=40))),'wrong role or input')
    return p


def options(name,tag,exe=None,loader=(),**kwargs):
    return argparse.Namespace(source=Path(name),output=Path(tag+'-'+name),binary_sha=BIN,
                              jobs=1,exe=exe,loader=loader,**kwargs)


def panel(args,inputs):
    fit,records=transfer_trial.plain(args,lambda f:[('repeat',f['target'])]+
                                      [(f'i{i:02}',x) for i,x in enumerate(inputs)])
    rows=[]
    for name,(result,v) in records.items():
        t=result['ticks']
        d,y=classify(fit['target'],t,fit['rule'])
        spikes=result['events']
        r=score(y,520,spikes)
        rows.append(dict(source=fit['name'],case=name,group='repeat' if name=='repeat' else
                         'positive' if y==YES else 'remote' if d>40 else 'near',
                         t2=t[1],t3=t[2],d=d,label=y,events=' '.join(map(str,spikes)),
                         latency=round((r['in_window'][0]-520)/20,2) if r['in_window'] else '',
                         early=len(r['early']),late=len(r['late']),repeated=int(r['repeated']),
                         correct=int(r['correct']),missed=int(r['missed']),false=int(r['false_response']),
                         graph=result['graph'],recording=result['recording']))
    return rows


def measurement(name,mode,p,exe=None,loader=()):
    args=options(name,mode,exe,loader,modes=['mixed'],seconds=20,seed=p['seed'])
    if mode=='panel':
        rows=panel(args,p['inputs'])
    elif mode=='flow':
        rows=stream_trial.measure(args)
    else:
        raise ValueError(mode)
    transfer_trial.report(args,rows)
    return rows


def grid(name,exe,loader,engine):
    target=Path('grid')/name
    probes=target.with_name('probe-'+name)
    opt=['--loader',*loader] if loader else []
    if not target.exists():
        import os
        start=[] if os.access(engine,os.X_OK) else opt
        subprocess.run([sys.executable,HERE/'fixed_grid.py',name,target,'--exe',engine,*start],check=True)
    if not probes.exists():
        subprocess.run([sys.executable,HERE/'grid_probe.py',name,target,probes,'--exe',exe,*opt],check=True)
    from TimeLearner.limits.labelled_reader import verify
    inspect_grid(Path(name),verify(Path(name)))


def execute(args):
    packets=read(args.release)
    jobs={s['name']+a:(s,a) for s,a in read(Path('tasks.json'))}
    require(sha(args.exe)==BIN and shutil.disk_usage('.').free>=32*1024**3,'space or binary')
    Path('grid').mkdir(exist_ok=True)
    def one(name,mode):
        lock=Path(name+'.'+mode+'.done')
        if lock.exists():
            require(read(lock)['panel']==packets[name]['sha'],'changed release')
            return
        s,a=jobs[name]
        p=checked(s,a,packets[name])
        start=time.time()
        loader=['--loader',*args.loader] if args.loader else []
        with open(name+'.'+mode+'.log','xb') as log:
            if mode=='grid':
                cmd=[sys.executable,HERE/'series_test.py',args.release,args.exe,'--single',name,mode,
                     '--engine',args.engine,*loader]
            else:
                cmd=[sys.executable,HERE/'series_test.py',args.release,args.exe,'--single',name,mode,*loader]
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
        write(lock,dict(name=name,mode=mode,start=start,wall=time.time()-start,panel=packets[name]['sha'],
                        binding=packets[name]['lock'],binary=BIN))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures={pool.submit(one,name,mode):(name,mode) for mode in args.modes for name in sorted(packets)}
        errors=[]
        for f in as_completed(futures):
            try:
                f.result()
                print('done',*futures[f],flush=True)
            except Exception as e:
                errors.append(futures[f])
                print('inspect',*futures[f],str(e),flush=True)
        require(not errors,'incomplete control '+str(errors))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('release',type=Path)
    p.add_argument('exe',type=Path)
    p.add_argument('--loader',nargs=2,default=[])
    p.add_argument('--engine',type=Path,default=Path('../grid/run'))
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--modes',nargs='+',choices=['panel','grid','flow'],default=['panel','grid','flow'])
    p.add_argument('--single',nargs=2)
    a=p.parse_args()
    if a.single:
        name,mode=a.single
        spec,arm=next((x,k) for x,k in read(Path('tasks.json')) if x['name']+k==name)
        release=checked(spec,arm,read(a.release)[name])
        if mode=='grid':
            grid(name,a.exe,a.loader,a.engine)
        else:
            measurement(name,mode,release,a.exe,a.loader)
    else:
        execute(a)
