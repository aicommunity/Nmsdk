"""Execution of a fixed joint experiment. Only teaching tasks are present on workers."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import shutil
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import CURRENT,PRIOR,HOSTS,variants,groups,code,read,sha,write,require
from TimeLearner.limits.cycle_gate import freeze
from TimeLearner.limits.series_fit import command


def decision(s,a,mode):
    name=s['name']+a
    path=Path(name+'-'+mode)
    parent=Path(name+'-base')
    if mode not in ('base','previous'):
        original=decision(s,a,'base')
        if original['state']!='model':
            require(not path.exists(),'child of failed scheme')
            return dict(state='blocked',arm=mode,target=s['name'],procedure=a,base=code(original))
        # A registered rule requiring one contact per address cannot
        # start from a collocated pair. Retain the first physical refusal.
        failed=Path(name+'-fixed.frozen')
        if (mode in ('joint','structure') and not path.exists() and failed.exists() and
                read(failed)['state']=='packet_scope_requires_four'):
            return dict(state='blocked_scope',arm=mode,target=s['name'],procedure=a,
                        base=code(original),reason=sha(failed))
        return freeze(path,s,a,mode,CURRENT,parent)
    return freeze(path,s,a,mode,CURRENT if mode=='base' else PRIOR)


def trained(s,a,mode,current,prior):
    key=s['name']+a
    name=key+'-'+mode
    path=Path(name)
    end=Path(name+'.frozen')
    if end.exists():
        require(read(end)==decision(s,a,mode),'changed past result '+name)
        return
    require(not path.exists() or (mode=='fixed' and (path/'project/usage.json').exists()),'partial folder '+name)
    child=mode not in ('base','previous')
    rc=0
    if mode=='fixed' and (path/'project/usage.json').exists():
        require(decision(s,a,mode)['state']=='packet_scope_requires_four','incomplete rerun')
    elif mode in ('joint','structure') and read(Path(key+'-fixed.frozen'))['state']=='packet_scope_requires_four':
        pass
    elif not child or read(Path(key+'-base.frozen'))['state']=='model':
        args=command(s,a,prior if mode=='previous' else current,path)
        args[4]=PRIOR if mode=='previous' else CURRENT
        if child:
            args.extend(['--family','2','--resume-structure',key+'-base','--adjust',mode,
                         '--scope','4' if mode=='structure' else '2'])
        with open(name+'.log','xb') as f:
            rc=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT).returncode
    result=decision(s,a,mode)
    require(not rc or result['state']=='timeout' or result['state'].startswith('packet_first_contact_'),
            'worker error '+name)
    write(end,result)
    print('frozen',name,int(time.time()),flush=True)


def launch(args):
    p=Path('tasks.json')
    require(sha(p)==args.digest and sha(args.current)==CURRENT and sha(args.prior)==PRIOR,
            'worker binding')
    tasks=read(p)
    require(len({(s['name'],a) for s,a in tasks})==len(tasks) and
            all(a in groups(int(s['name'][1:])-1) and s['nodes'][a]==args.node for s,a in tasks),
            'assignment')
    def one(spec,a):
        # The control input is never supplied to this process.
        for mode in variants(a):
            require(shutil.disk_usage('.').free>=16*1024**3,'free space')
            trained(spec,a,mode,args.current,args.prior)
    failed=[]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending={pool.submit(one,s,a):s['name']+a for s,a in tasks if
                 args.first<=int(s['name'][1:])<=args.last}
        for f in as_completed(pending):
            try:
                f.result()
            except Exception as e:
                failed.append(pending[f])
                print('inspect',pending[f],str(e),flush=True)
    require(not failed,'incomplete assignments '+str(failed))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('node',type=int,choices=HOSTS)
    p.add_argument('digest')
    p.add_argument('current',type=Path)
    p.add_argument('prior',type=Path)
    p.add_argument('jobs',type=int,choices=range(1,13))
    p.add_argument('--first',type=int,default=1)
    p.add_argument('--last',type=int,default=16)
    launch(p.parse_args())
