"""L09 training only. Workers receive neither the protocol seed nor the test panel."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import shutil
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import BIN,read,sha,write,require,expected,ARMS,RULE
from TimeLearner.limits.labelled_reader import verify

PROGRAM=Path(__file__).resolve().with_name('development.py')


def command(spec,a,exe,folder):
    method,r,version=a
    args=[sys.executable,str(PROGRAM),str(spec['nodes'][a]),str(exe),BIN,str(folder),
          method,RULE[r],*map(str,spec['target'][1:3]),'--limit','1500','--export']
    for row in spec['cal'][r]:
        args+=['--calibration',*map(str,row[1:3])]
    if version=='3':
        args+=['--presentations','active']
    elif method=='D':
        args+=['--first-contact']
    return args


def record(path,spec,a):
    job=read(path/'job.json')
    require(job==expected(spec,a),'job differs from protocol')
    usage=read(path/'project/usage.json')
    status=dict(name=spec['name']+a,job=sha(path/'job.json'),usage=sha(path/'project/usage.json'),
                parameters=sha(path/'project/Parameters_00.xml'),node=job['node'])
    if usage['code']=='timeout':
        require(usage['wall']>=job['limit'] and usage['binary']==BIN and usage['task']==status['job'],
                'wrong timeout')
        return dict(**status,state='timeout')
    fit=verify(path)
    require(fit['target']==spec['target'] and fit['binary']==BIN and fit['rule']==RULE[a[1]],'wrong fit')
    net={}
    if fit['success']:
        net={f:sha(path/'project/network'/f) for f in ('connections.json','Model_00.xml','Parameters_00.xml')}
    return dict(**status,state='model' if fit['success'] else 'gap',signal=fit['signal'],
                windows=fit['windows'],model=fit['model'],graph=net,threshold=fit['threshold'])


def launch(args):
    p=Path('tasks.json')
    tasks=read(p)
    require(sha(p)==args.digest and sha(args.exe)==BIN and
            len(set((s['name'],a) for s,a in tasks))==len(tasks),'dispatch or executable')
    require(all(set(s)=={'name','target','cal','order','nodes','draw'} and a in ARMS and
                s['nodes'][a]==args.node for s,a in tasks),'wrong node or task')
    require(shutil.disk_usage('.').free>=32*1024**3,'insufficient space')
    def one(spec,a):
        name=spec['name']+a
        folder=Path(name)
        end=Path(name+'.frozen')
        if end.exists():
            require(read(end)==record(folder,spec,a),'changed freeze')
            return 'verified '+name
        require(not folder.exists(),'partial run needs review '+name)
        with open(name+'.log','xb') as f:
            rc=subprocess.run(command(spec,a,args.exe,folder),stdout=f,stderr=subprocess.STDOUT).returncode
        data=record(folder,spec,a)
        require(not rc or data['state']=='timeout','failed process '+name)
        write(end,data)
        return 'sealed '+name
    tasks=[(s,a) for s,a in tasks if args.first<=int(s['name'][1:])<=args.last]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        work={pool.submit(one,s,a):s['name']+a for s,a in tasks}
        failed=[]
        for w in as_completed(work):
            try:
                print(w.result(),int(time.time()),flush=True)
            except Exception as e:
                failed.append(work[w])
                print('inspect',work[w],str(e),flush=True)
        require(not failed,'incomplete assignments '+str(failed))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('node',type=int,choices=[11,12,17])
    p.add_argument('exe',type=Path)
    p.add_argument('digest')
    p.add_argument('jobs',type=int)
    p.add_argument('--first',type=int,default=1)
    p.add_argument('--last',type=int,default=20)
    launch(p.parse_args())
