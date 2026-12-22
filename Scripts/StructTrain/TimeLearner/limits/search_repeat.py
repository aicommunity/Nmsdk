"""Cross-host checks for a retrained result, a boundary input and a continuous recording."""
import argparse
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_fit import BINARY,code,read,sha,require,decision,train
from TimeLearner.limits.cycle_test import measure
from TimeLearner.limits.areas import table


def tasks(root):
    jobs={}
    for n in (4,11,12,17):
        for s,a,modes in read(root/f'node{n}.json'):
            for mode in modes:
                jobs[s['name']+a+'-'+mode]=(s,a,mode)
    return jobs


def recreate(selected,node,exe):
    require(sha(exe)==BINARY and node in (4,11,12,17),'wrong replica')
    for s,a,modes in read(selected):
        require(s['nodes'][a]!=node,'same machine')
        s['nodes'][a]=node
        for mode in modes:
            train(s,a,mode,exe)


def training(home,jobs,folder):
    rows=[]
    for stamp in sorted(folder.glob('H*.frozen')):
        k=stamp.stem
        s,a,mode=jobs[k]
        other=read(stamp)
        node=other['node']
        require(node!=s['nodes'][a],'same host')
        trial=dict(s,nodes=dict(s['nodes'],**{a:node}))
        try:
            os.chdir(folder)
            require(decision(trial,a,mode)==other,'repeat fit')
        finally:
            os.chdir(home)
        original=decision(s,a,mode)
        require(original==read(Path(stamp.name)),'original fit')
        keys=['state','arm','target','procedure','binary','model','origin','graph','theta','signal','windows','files']
        require(all(original.get(x)==other.get(x) for x in keys),'posterior mismatch')
        require(original['state'] in ('gap','model') and original['signal'],'no measured comparison')
        rows.append(dict(source=k,host=s['nodes'][a],repeat=node,state=other['state'],
                         signal=other['signal'],graph=other.get('graph'),theta=other.get('theta')))
    require(bool(rows),'missing replica')
    return rows


def recheck(home,root,folder):
    k=(folder/'selected.txt').read_text().strip()
    original=read(home/(k+'.frozen'))
    require(original['state']=='model' and original['node']==12,'wrong flow original')
    pkt=read(root/'sealed'/(k+'.closed'))
    rows=[]
    for mode in ('panel','flow'):
        trace=Path(mode+'-'+k)
        stamp=k+'.'+mode+'.done'
        with redirect_stdout(io.StringIO()):
            measure(k,mode,pkt,BINARY)
        require(sha(home/trace/'results.csv')==sha(folder/trace/'results.csv'),'changed responses')
        for where in (home,folder):
            d=read(where/stamp)
            require(d['input']==code(pkt) and d['results']==sha(where/trace/'results.csv') and
                    d['seal']==sha(home/(k+'.frozen')),'unbound recheck')
        checks=sorted((home/trace).glob('*/Signals/trace.csv'))
        require(len(checks)==(42 if mode=='panel' else 1),'unexpected trace count')
        for path in checks:
            rel=path.relative_to(home)
            require(sha(path)==sha(folder/rel),'different trace')
            rows.append(dict(source=k,trial=mode,case=rel.parts[1],host=12,repeat=4,
                             signal=sha(path),theta=original['theta'],graph=original['graph']))
        if mode=='flow':
            for key in ('mixed.json','mixed/whole.json','mixed/embedded.json'):
                require(sha(home/trace/key)==sha(folder/trace/key),'different stream')
        else:
            for path in checks:
                result=path.parents[1]/'result.json'
                require(read(result)==read(folder/result.relative_to(home)),'unmatched input')
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='operation',required=True)
    train_p=sub.add_parser('train')
    train_p.add_argument('tasks',type=Path)
    train_p.add_argument('node',type=int)
    train_p.add_argument('exe',type=Path)
    check_p=sub.add_parser('compare')
    for key in ('root','trained','tested','out'):
        check_p.add_argument(key,type=Path)
    a=p.parse_args()
    if a.operation=='train':
        recreate(a.tasks,a.node,a.exe.resolve())
    else:
        home=Path.cwd()
        check=training(home,tasks(a.root),a.trained.resolve())
        again=recheck(home,a.root.resolve(),a.tested.resolve())
        a.out.mkdir()
        table(a.out/'fit_repeat.csv',check)
        table(a.out/'signal_repeat.csv',again)
        print(len(check),'retrained,',len(again),'replayed recordings')
