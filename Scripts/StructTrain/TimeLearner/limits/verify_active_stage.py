"""Audit one teacher round and compare errors on a common unqueried part of each open map."""
import argparse
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.active_trial import candidates,check_round,read,verify,sha,properties,require
from TimeLearner.limits.protocol import classify,YES,NO,UNGRADED
from TimeLearner.limits.fixed_grid import encode
from TimeLearner.limits.areas import table


def assess(root,tag):
    folder=root/(tag+'-base')
    base=read(folder/'job.json')
    spec=base['calibration']
    train=[r for r in spec['rows'] if r['role']=='train']
    cal=[r for r in spec['rows'] if r['role']=='calibration']
    target=verify(folder)['target']
    groups={}
    omit={tuple(r['ticks']) for r in spec['rows']}
    omit.add(tuple(target))
    for group in [tag,tag+'v']:
        q=root/(group+'-query')
        if not q.exists():
            continue
        job=read(q/'job.json')
        pool=job['calibration']['queries']['pool']
        exclude={tuple(t) for t in pool}
        require(len(exclude)==len(pool) and not exclude.intersection(tuple(t['ticks']) for t in spec['rows']),
                'duplicate or overlapping pool')
        require(group==tag or pool==candidates(train,spec['rule'],12528),'unexpected proposals')
        omit.update(exclude)
        preview=dict(spec,rows=train,queries=dict(pool=pool,limit=2))
        expected=dict(base,calibration=preview,node=job['node'])
        expected.pop('export')
        require(job==expected,'unexpected source')
        result=check_round(q,preview)
        require(json.loads(json.dumps(result))==read(q/'choice.json'),'changed teacher selection')
        e=json.loads(properties(q/'project')['PacketEvidence'])
        groups[group]=(result,e,read(q/'project/usage.json'))
    require(groups,'missing query')
    def score(f,folder):
        path=root/'maps'/folder.name
        if not f['success']:
            require(not path.exists(),'unauthorized measurement')
            return {}
        h=read(path/'source.json')
        model=json.loads(properties(folder/'project')['PacketModel'])
        require(h['model']==f['model'] and h['data']==sha(path/'peaks.gz') and
                (path/'model.txt').read_text()==encode(f,model),'wrong graph')
        t=f['threshold']
        p=n=miss=bad=tm=tb=0
        with gzip.open(path/'peaks.gz','rt') as z:
            for x in range(60,441):
                for y in range(x+40,481):
                    u,v,a,l,h,k=next(z).split()
                    require((int(u),int(v))==(x,y),'map order')
                    ticks=(20,x,y,520)
                    label=classify(target,ticks,spec['rule'])[1]
                    a,l,h=map(float,(a,l,h))
                    m=label==YES and not a<t<=l
                    b=label==NO and max(a,l,h)>=t
                    tm+=m
                    tb+=b
                    if ticks not in omit:
                        p+=label==YES
                        n+=label==NO
                        miss+=m
                        bad+=b
            require(not z.read(),'trailing data')
        s=read(path/'summary.json')
        require(tm==s['positive']-s['counts'].get('accept_hit',0) and tb==s['false'],'grid disagreement')
        return dict(missed=miss,false=bad,positive=p,negative=n,open_missed=tm,open_false=tb)
    def one(name,mode='base',query=None,active=False):
        folder=root/name
        f=verify(folder)
        job=read(folder/'job.json')
        evidence=json.loads(properties(folder/'project')['PacketEvidence'])
        use=read(folder/'project/usage.json')
        require(f['target']==target and f['method']==tag[0] and f['binary']==base['binary'],'wrong method')
        cases=list(train)
        if mode=='omit':
            import random
            from TimeLearner.limits.development import task
            from TimeLearner.limits.labelled_reader import design
            original=task(tag[0],1,target,spec['rule'],[r['ticks'] for r in cal])
            cases=[r for r in design(original)[0] if r['role']=='train' and r['ticks']!=target]
            random.Random(12528).shuffle(cases)
        physical=cpu=count=queries=usable=0
        answer=[]
        if query:
            choice,e,usage=groups[query]
            ids=choice['requests'] if active else [0,1]
            for i in ids:
                ticks=choice['pool'][i]
                y=classify(target,ticks,spec['rule'])[1]
                answer.append(y)
                if y!=UNGRADED:
                    usable+=1
                    cases.append(dict(ticks=ticks,label=y,role='train' if mode=='train' else 'calibration'))
            require(read(folder/'receipt.json')==dict(active=active,source=choice['source'],indices=ids,
                    physical=choice['physical'],answers=answer),'receipt mismatch')
            if mode=='threshold':
                require(e['passes']==evidence['passes'] and e['request']==evidence['request'],'changed proposal')
            queries=len(ids)
            count=len(choice['pool'])
            if active:
                physical=choice['physical']
                cpu=usage['cpu']
        require(job==dict(base,calibration=dict(spec,rows=cases+cal),node=job['node']),'unexpected teaching rows')
        return dict(name=name,method=f['method'],target=tag[1:],mode=mode,active=int(active),
                    policy=('visible' if query.endswith('v') else 'center') if query else '',
                    cost_pool=count if active else 0,request_count=queries,usable=usable,labels=','.join(answer),
                    query_presentations=physical,fit_presentations=evidence['presentations']+f['windows'],
                    total=physical+evidence['presentations']+f['windows'],cpu=use['cpu']+cpu,
                    passes=len(evidence['passes']),node=f['node'],success=int(f['success']),
                    threshold=f['threshold'],signal=f['signal'],job=sha(folder/'job.json'),**score(f,folder))
    baseline=one(tag+'-base')
    yield baseline
    if (root/(tag+'-base-omit')).exists():
        yield one(tag+'-base-omit','omit')
    for group in groups:
        modes=['train','threshold'] if group==tag or tag in ('A04','A10') else ['train']
        for mode in modes:
            for active in (False,True):
                row=one(group+'-'+mode+('-active' if active else ''),mode,group,active)
                if row['success']:
                    cost=row['total']-baseline['total']
                    for metric in ('missed','false'):
                        improvement=baseline[metric]-row[metric]
                        row[metric+'_gain_per_label']=improvement/row['request_count']
                        row[metric+'_gain_per_100_extra']=100*improvement/cost if cost>0 else ''
                yield row


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('cases',nargs='+')
    a=p.parse_args()
    table(a.dest,[row for tag in a.cases for row in assess(a.source,tag)])
