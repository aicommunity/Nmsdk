"""Open diagnostic of training gaps. Never create a trained model or test on held-out inputs."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import require,read,CURRENT
from TimeLearner.limits.fixed_grid import encode,verify,properties
from TimeLearner.limits.labelled_reader import bounds,study_requests,N,SAMPLE,HEADER
from TimeLearner.limits.areas import table

ASSIGNMENTS=('G07DT3','G16DT3','G06AE3','G07AE3','G08AE3')


def inspect(folder,exe):
    name=folder.name
    fit=verify(folder)
    lock=read(folder.with_suffix('.frozen'))
    require(lock['state']=='gap' and lock['signal']==fit['signal'] and fit['binary']==CURRENT and
            not fit['success'] and name.endswith('-base'),'unverified rejection')
    q=json.loads(properties(folder/'project')['PacketEvidence'])['request']
    method=fit['method']
    require(method==name[3] and (method=='A' or (q['middle_contacts']==1 and q['tip']>q['length'])),
            'not four separate contacts')
    rows=fit['observations']
    n=sum(r['role']=='train' for r in rows)
    require(0<n<=len(rows) and all((r['role']=='train')==(i<n) for i,r in enumerate(rows)),
            'training panel order')
    fit['threshold']=.99  # suppressed discharge, potential only
    args=[str(exe.resolve())]
    for r in rows:
        t=r['ticks']
        require(len(t)==4 and t[0]==20 and t[-1]==520,'different end points')
        args.extend(map(str,t[1:3]))
    path,=list((folder/'project/raw').glob('*.raw.gz'))
    records=gzip.decompress(path.read_bytes()).split(b'\n',1)[1]
    size=HEADER.size+N*SAMPLE.size
    def trace(i):
        return [s[3] for s in SAMPLE.iter_unpack(records[i*size+HEADER.size:(i+1)*size])]
    m=fit['measurement']
    pos,neg=m['upper_row'],m['lower_row']
    u,v=trace(pos),trace(neg)
    require(len(u)==len(v)==1600 and u!=[] and rows[pos]['ticks']!=rows[neg]['ticks'],'original pair')
    results=[]
    for i in range(5):
        history=results+[{'score':0.} for _ in range(5-len(results))]
        request=study_requests(q,method,dict(mode='fixed',scope=2,rank=0),history)[i]
        inp=encode(fit,dict(request=request))
        p=subprocess.run(args,input=inp,text=True,stdout=subprocess.PIPE,timeout=45,check=True)
        tokens=[line.split() for line in p.stdout.splitlines()]
        values=[dict(zip(('early','late','tail'),map(float,x[:3]))) for x in tokens]
        fronts=[list(map(int,x[3:])) for x in tokens]
        require(len(values)==len(rows) and all(len(r)==3 and all(0<=x<.99 for x in r.values())
                for r in values),'missing potential')
        err=max(abs(r[k]-o[k]) for r,o in zip(rows,values) for k in o)
        if i==0:
            require(err<1e-10,'reference does not reproduce NeuroModeler')
        train=bounds(rows[:n],values[:n])
        all_rows=bounds(rows,values)
        score=(train['high']-train['low'])/(train['high']+train['low'])
        results.append(dict(source=name,signal=fit['signal'],step=i,trial=('origin','C-','C+','RC','R-')[i],
                            score=score,source_positive=rows[pos]['ticks'],source_negative=rows[neg]['ticks'],
                            front_positive=fronts[pos],front_negative=fronts[neg],
                            same_fronts=int(fronts[pos]==fronts[neg]) if method=='A' else None,
                            same_samples=sum(x==y for x,y in zip(u,v)) if i==0 else None,
                            max_signal_diff=max(abs(x-y) for x,y in zip(u,v)) if i==0 else None,
                            train=n,total=len(rows),error=err if i==0 else None,
                            **all_rows,width=all_rows['high']-all_rows['low'],
                            positive_gap=int(all_rows['high']>all_rows['low']),
                            request=json.dumps(request,sort_keys=True)))
    ordered=study_requests(q,method,dict(mode='fixed',scope=2,rank=0),results)
    require([json.loads(r['request']) for r in results]==ordered,'probe order')
    best=max(range(len(results)),key=lambda i:results[i]['score'])
    for i,r in enumerate(results):
        r['selected']=int(i==best)
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path)
    parser.add_argument('output',type=Path)
    a=parser.parse_args()
    records=[]
    for k in ASSIGNMENTS:
        result=inspect(Path(k+'-base'),a.exe)
        print(k,result[0]['same_samples'],result[0]['front_positive'],result[0]['front_negative'],result[0]['error'])
        records.extend(result)
    table(a.output,records)
