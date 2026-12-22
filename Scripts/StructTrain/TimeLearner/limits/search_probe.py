"""Evaluate previously frozen models. Keep per-model copies and count the centre separately."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_fit import BINARY,read,sha,write,code,decision,require
from TimeLearner.limits.cycle_gate import guard_panel
from TimeLearner.limits.cycle_test import measure


def validate(s,a,pkt):
    if a[1]=='E' and s['name'].startswith(('H','R')):
        from TimeLearner.limits.independent import controls,identity,dist
        from TimeLearner.limits.search_fit import reserved_neighbours
        require(a[2]=='3' and set(pkt)=={'seed','inputs'} and type(pkt['seed']) is int,'exact controls')
        hidden=reserved_neighbours(s)
        rows=pkt['inputs']
        require(len(rows)==32 and len(set(map(identity,rows)))==32 and
                list(map(tuple,rows[:2]))==hidden,'withheld nearest neighbours')
        seen=(controls(s['target'])-set(hidden))|set(map(identity,s['cal']['T']))
        for i,r in enumerate(rows):
            from TimeLearner.limits.protocol import fixed
            d=dist(fixed(r),s['target'])
            require(identity(r) not in seen and (d==1 if i<2 else 2<=d<=10 if i<16 else d>40),
                    'incorrect or reused exact example')
        return pkt
    checked=guard_panel(s,a,pkt)
    # Negative controls for direct leaks and global translations of previously exposed inputs.
    for t in (s['target'],*s['cal']['T'],[x+37 for x in s['target']]):
        try:
            guard_panel(s,a,dict(pkt,inputs=[t]+pkt['inputs'][1:]))
        except ValueError as ex:
            if str(ex)=='overlap with teaching':
                continue
            raise
        raise RuntimeError('teacher overlap not detected')
    return checked


def release(plan,box,open_trial):
    entries={}
    for s,a,arms in plan:
        key=s['name']+a
        for arm in arms:
            name=key+'-'+arm
            stamp=Path(name+'.frozen')
            proof=decision(s,a,arm)
            require(read(stamp)==proof,'changed training')
            if proof['state']!='model':
                continue
            pkt=validate(s,a,read(box/(key+'.open' if open_trial else name+'.closed')))
            entries[name]=dict(seal=sha(stamp),packet=pkt,graph=proof['graph'],identity=code(pkt))
    return entries


def inspect(plan,released):
    authorized={}
    for s,a,arms in plan:
        key=s['name']+a
        for arm in arms:
            name=key+'-'+arm
            proof=decision(s,a,arm)
            stamp=Path(name+'.frozen')
            require(read(stamp)==proof,'changed decision')
            if proof['state']!='model':
                require(name not in released,'unready classifier')
                continue
            auth=released[name]
            require(auth['graph']==proof['graph'] and auth['seal']==sha(stamp) and
                    auth['identity']==code(auth['packet']),'changed release')
            authorized[name]=validate(s,a,auth['packet'])
    require(set(released)==set(authorized),'unknown release')
    return authorized


def probe(a):
    plan=read(a.training)
    require(sha(a.training)==a.digest and (a.exe is None or sha(a.exe)==BINARY),'changed program or tasks')
    if a.open_drill:
        require(all(s['name'].startswith(('G','R')) for s,arm,arms in plan),'open drill requires old targets')
        if not a.release.exists():
            write(a.release,release(plan,a.open_drill,True))
        require(read(a.release)==release(plan,a.open_drill,True),'open release mismatch')
    else:
        require(sha(a.release)==a.receipt,'changed release')
    queue=inspect(plan,read(a.release))
    def one(name):
        mode=a.mode
        out=Path(mode+'-'+name)
        stamp=Path(name+'.'+mode+'.done')
        packet=queue[name]
        if mode=='flow2':
            packet=dict(packet,seed=packet['seed']^0x40000000)
        digest=code(packet)
        if stamp.exists():
            require(read(stamp)['input']==digest and read(stamp)['seal']==sha(Path(name+'.frozen')),
                    'wrong stamp')
            if a.exe:
                return
        start=time.monotonic()
        require(not a.exe or not out.exists(),'incomplete project')
        measure(name,mode,packet,BINARY,a.exe,a.loader,jobs=a.per)
        if a.exe:
            write(stamp,dict(wall=time.monotonic()-start,input=digest,seal=sha(Path(name+'.frozen')),
                             results=sha(out/'results.csv')))
        require(read(stamp)['results']==sha(out/'results.csv'),'changed result')
        print(mode,name,'verified',flush=True)
    allowed=[name for name in sorted(queue) if a.mode=='panel' or
             name[3:6] in ('DT3','AT3') and int(name[1:3]) <= (4 if a.mode=='flow' else 2)]
    with ThreadPoolExecutor(a.parallel) as pool:
        futures=[pool.submit(one,name) for name in allowed if not a.only or name in a.only]
        for f in as_completed(futures):
            f.result()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('training',type=Path)
    p.add_argument('digest')
    p.add_argument('release',type=Path)
    p.add_argument('mode',choices=('panel','flow','flow2'))
    p.add_argument('--exe',type=Path)
    p.add_argument('--loader',nargs=2,default=[])
    p.add_argument('--only',nargs='+')
    p.add_argument('--parallel',type=int,default=1)
    p.add_argument('--per',type=int,default=1)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--open-drill',type=Path)
    g.add_argument('--receipt')
    probe(p.parse_args())
