"""One external teacher round. Query-only projects never receive a target or calibration row."""
import argparse
import json
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.development import task,execute
from TimeLearner.limits.labelled_reader import bounds, require, design, sha, properties, verify
from TimeLearner.limits.protocol import fixed, classify, YES, NO, UNGRADED
from TimeLearner.packet_project_worker import write


def read(path):
    return json.loads(path.read_bytes())


def candidates(train,rule,seed):
    """Propose new inputs from visible presentations only, prior to calibration."""
    eligible=[r['ticks'] for r in train if r['label']==YES]
    x,y=[(min(a)+max(a))//2 for a in zip(*[r[1:3] for r in eligible])]
    seen={tuple(r['ticks']) for r in train}
    steps=[(-7,7),(7,-7),(7,7),(-7,-7),(-15,15),(15,-15),
           (31,-3),(-31,-3),(-3,31),(-3,-31),(9,2),(-5,-9),(-9,-5),(2,9)]
    if rule=='exact':
        steps=[(2,0),(0,-2),(-2,0),(0,2),(1,2),(-1,-2),(-2,1),(2,-1)]
    proposed=[]
    for i,j in [(x+dx,y+dy) for dx,dy in steps]+[(60,101),(439,479),(210,252)]:
        t=(20,i,j,520)
        if i>=60 and j<=480 and j-i>=40 and t not in seen:
            proposed.append(list(fixed(t)))
            seen.add(t)
    rng=random.Random(seed+1)
    pool=proposed[:10]
    rng.shuffle(pool)
    require(2<=len(pool)<=12,'pool size')
    return pool


def prepare(a):
    target = list(fixed([20,*a.target,520]))
    job=task(a.method,1,target,a.rule,[[20,*p,520] for p in a.calibration])
    rows,_=design(job)
    train = [r for r in rows if r['role']=='train' and (not a.omit or r['ticks']!=target)]
    calibration = [r for r in rows if r['role']=='calibration']
    require({r['label'] for r in train}=={YES,NO},'missing class')
    random.Random(a.seed).shuffle(train)
    spec=dict(version=3,rule=a.rule,plastic=True,rows=train)
    if a.contact:
        require(a.method=='D','wrong method')
        spec['contact_search']='paired'
    if a.path:
        require(a.method=='A','wrong method')
        spec['path_search']='stem'
    job.update(target=[],calibration=spec,node=a.node,binary=a.expected_sha,limit=a.limit)
    pool=candidates(train,a.rule,a.seed)
    require(not {tuple(r['ticks']) for r in calibration}.intersection(map(tuple,pool)),
            'reserve the entire pool before assigning calibration')
    return job,target,calibration,pool


def check_round(folder,spec):
    job=read(folder/'job.json')
    project=folder/'project'
    p=properties(project)
    usage=read(project/'usage.json')
    before=read(project/'initial.json')
    component={'A':'NNeuronAxoneTimeLearner','D':'NNeuronTimeLearnerBranch'}[job['method']]
    require(usage['initial']==sha(project/'initial.json') and usage['node']==job['node'] and
            job['baseline']==1 and job['robust'] and not before['PacketModel'],'source project')
    for props,flag in [(before,'1'),(p,'0')]:
        require(props['component']==component and props['IsNeedToTrain']==flag and
                props['PacketBaseline']=='1' and props['PacketMode']=='1' and props['PacketRobustness']=='1' and
                all(json.loads(props['Packet'+k])==job[k.lower()] for k in ('Target','Inputs','Calibration')),
                'teacher request or component')
    require(usage['code']==0 and usage['parameters']==sha(project/'Parameters_00.xml') and
            usage['task']==sha(folder/'job.json') and job['target']==[] and job['train'] and
            job['binary']==usage['binary'] and not job['model'] and not job['inputs'] and
            not job.get('export') and p['PacketTarget']=='[]' and p['IsNeedToTrain']=='0' and
            p['PacketMode']=='1' and p['PacketPhase']=='AwaitTeacher' and not p['PacketModel']
            and not p['PacketError'] and int(p['PacketWindows'])==0 and
            spec==job['calibration']==json.loads(p['PacketCalibration']),'invalid query project')
    e=json.loads(p['PacketEvidence'])
    train=spec['rows']
    q=e['query']
    pool=spec['queries']['pool']
    require(all(r['role']=='train' for r in train) and not
            {tuple(r['ticks']) for r in train}.intersection(map(tuple,pool)),'query leak')
    for ep in e['passes']:
        obs=ep['observations']
        require(len(obs)==len(train) and all(t['label']==o['label'] and t['ticks']==o['source']
                for t,o in zip(train,obs)),'foreign training input')
        b=bounds(train,obs)
        require(abs(ep['score']-(b['high']-b['low'])/(b['high']+b['low']))<1e-12,'training score')
    ranking=sorted(range(len(e['passes'])),key=lambda i:-e['passes'][i]['score'])
    best=ranking[0]
    other=next((k for k in ranking if e['passes'][k]['request']!=e['passes'][best]['request']),None)
    order=[best]+([] if other is None else [other])
    require(e['selected']==best and e['request']==e['passes'][best]['request'] and
            [r['pass'] for r in q['trials']]==order and q['presentations']==len(order)*len(pool)
            and e['presentations']==len(e['passes'])*len(train),'query candidates or cost')
    from TimeLearner.limits.labelled_reader import verify_contact_search,verify_path_search
    if 'contact_search' in spec:
        verify_contact_search(e['passes'],train)
    if 'path_search' in spec:
        verify_path_search(e['passes'],train,spec['path_search'])
    require(e['label_version']==3 and e['baseline']==job['baseline'] and len(e['binding'])==64 and
            e['request']['ticks' if job['method']=='D' else 'center']==[20,187,353,520],'query binding')
    votes=[[] for _ in pool]
    for trial in q['trials']:
        b=bounds(train,e['passes'][trial['pass']]['observations'])
        t=(b['high']+b['low'])*.5
        require(trial['theta']==t and len(trial['peaks'])==len(pool),'threshold or count')
        for i,v in enumerate(trial['peaks']):
            require(len(v)==3 and all(0<=x<1 for x in v),'invalid peaks')
            votes[i].append((max(v)>=t,abs(max(v)-t)/t))
    def rank(i):
        return len(set(x for x,_ in votes[i]))==1,min(y for _,y in votes[i]),i
    requests=sorted(range(len(pool)),key=rank)[:spec['queries']['limit']]
    require(requests==q['requests'],'selection mismatch')
    return dict(requests=requests,physical=e['presentations']+q['presentations'],pool=pool,
                predictions=votes,graph=e['request'],source=sha(folder/'job.json'),
                evidence=usage['parameters'])


def launch(a):
    job,target,calibration,pool=prepare(a)
    require(sha(a.executable)==a.expected_sha,'wrong binary')
    base=Path('/media/user/Data' if a.node==17 else '/home/user')/'Nmsdk-TimeLearner-Research'
    template=Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+a.method)
    a.cold=None
    spec=job['calibration']
    preview=dict(spec,queries=dict(pool=pool,limit=2))
    if a.mode=='query':
        a.export=False
        a.presentations=False
        job['calibration']=preview
        execute(a,job,base,template)
        result=check_round(a.folder,preview)
        write(a.folder/'choice.json',result)
        print('requested',result['requests'],[pool[j] for j in result['requests']])
        return
    extra=[]
    receipt=None
    if a.mode!='base':
        result=check_round(a.query,preview)
        require(json.loads(json.dumps(result))==read(a.query/'choice.json') and
                read(a.query/'job.json')==dict(job,calibration=preview),'query identity')
        indices=result['requests'] if a.active else list(range(2))
        receipt=dict(active=a.active,source=result['source'],indices=indices,physical=result['physical'],answers=[])
        for i in indices:
            t=pool[i]
            label=classify(target,t,a.rule)[1]
            receipt['answers'].append(label)
            if label!=UNGRADED:
                extra.append(dict(ticks=t,label=label,role='train' if a.mode=='train' else 'calibration'))
    spec['rows']=spec['rows']+extra+calibration
    design(job)
    job.update(export=True)
    a.export=True
    a.presentations=True
    execute(a,job,base,template)
    if receipt is not None:
        write(a.folder/'receipt.json',receipt)
    f=verify(a.folder)
    if a.mode=='threshold':
        before=json.loads(properties(a.query/'project')['PacketEvidence'])
        after=json.loads(properties(a.folder/'project')['PacketEvidence'])
        require(before['passes']==after['passes'] and result['graph']==after['request'],
                'calibration influenced structural search')
    print('admitted',f['success'],f['threshold'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('node',type=int,choices=[4,11,12,17])
    p.add_argument('executable',type=Path)
    p.add_argument('expected_sha')
    p.add_argument('folder',type=Path)
    p.add_argument('method',choices=['A','D'])
    p.add_argument('rule',choices=['exact','tolerant'])
    p.add_argument('target',type=int,nargs=2)
    p.add_argument('--calibration',type=int,nargs=2,action='append',required=True)
    p.add_argument('--seed',type=int,default=12528)
    p.add_argument('--limit',type=int,default=1500)
    p.add_argument('--mode',choices=['query','base','threshold','train'],required=True)
    p.add_argument('--query',type=Path)
    p.add_argument('--active',action='store_true')
    p.add_argument('--omit',action='store_true')
    p.add_argument('--contact',action='store_true')
    p.add_argument('--path',action='store_true')
    a=p.parse_args()
    require(bool(a.query)==(a.mode in ('threshold','train')) and
            (not a.active or a.query is not None),'query stage')
    launch(a)
