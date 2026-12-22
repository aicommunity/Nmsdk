"""L09. Seal construction refusals. Release a test only for a frozen, verified model."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import (verify,read,sha,write,expected,require,ARMS,BIN)
from TimeLearner.limits.series_fit import record
from TimeLearner.packet_project_worker import properties


def refusal(path,s,a):
    # No signal to read in this specific pre-measurement rejection.
    root=path/'project'
    before=read(root/'initial.json')
    after=properties(root)
    job=read(path/'job.json')
    usage=read(root/'usage.json')
    require(a in ('DE2','DT2') and job==expected(s,a) and usage['task']==sha(path/'job.json')
            and usage['code']==0 and usage['binary']==BIN and usage['node']==s['nodes'][a]
            and usage['parameters']==sha(root/'Parameters_00.xml') and usage['raw']==[]
            and usage['initial']==sha(root/'initial.json') and before['IsNeedToTrain']=='1'
            and after['IsNeedToTrain']=='0' and after['PacketPhase']=='Failed'
            and after['PacketWindows']=='0' and after['PacketModel']==after['PacketEvidence']==''
            and after['PacketError'] in ('packet_first_contact_unavailable','packet_first_contact_geometry'),
            'unknown pre-measurement rejection '+path.name)
    import json
    for p in (before,after):
        require(p['component']=='NNeuronTimeLearnerBranch' and
                all(json.loads(p['Packet'+k])==job[k.lower()] for k in ('Target','Calibration','Inputs')),
                'wrong component')
    return dict(name=s['name']+a,state=after['PacketError'],node=usage['node'],job=usage['task'],
                parameters=usage['parameters'],usage=sha(root/'usage.json'),windows=0)


def binding(s,a):
    name=s['name']+a
    path=Path(name)
    end=Path(name+'.frozen')
    data=read(end)
    check=refusal if data['state'].startswith('packet_first_contact_') else record
    require(check(path,s,a)==data,'changed model or assignment '+name)
    return data


def collect(out):
    batch={}
    for s,a in read(Path('tasks.json')):
        name=s['name']+a
        path=Path(name)
        end=Path(name+'.frozen')
        if not end.exists() and (path/'project/usage.json').exists():
            joblog=Path(name+'.log')
            if joblog.exists() and 'Failed packet_first_contact_' in joblog.read_text():
                write(end,refusal(path,s,a))
        if end.exists():
            data=binding(s,a)
            batch[name]=dict(lock=sha(end),data=data)
    write(out,batch)
    print('verified',len(batch),'models',sum(v['data']['state']=='model' for v in batch.values()))


def release(root,sha_lock,node,request,out,previous):
    require(sha(root/'lock.json')==sha_lock,'registry changed')
    series=verify(root)
    batch=read(request)
    earlier={}
    for p in previous:
        earlier.update(read(p))
    require(all(batch.get(k)==v for k,v in earlier.items()),'changed past trial')
    available={s['name']+a:(s,a) for s,h in series for a in ARMS if s['nodes'][a]==node}
    tests={}
    for name,row in batch.items():
        s,a=available[name]
        d=row['data']
        require(name==d['name'] and node==d['node'],'dispatch')
        if d['state']!='model' or name in earlier:
            continue
        require(d['graph'] and d['threshold'] and d['signal'] and d['model'],'unfrozen graph')
        panel=root/'sealed'/(name+'.closed')
        tests[name]=dict(lock=row['lock'],panel=read(panel),sha=sha(panel))
    write(out,tests)
    print('released',len(tests),'of',len(batch),'recorded assignments')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--root',type=Path)
    p.add_argument('--lock')
    p.add_argument('--node',type=int)
    p.add_argument('--request',type=Path)
    p.add_argument('--previous',type=Path,nargs='*',default=[])
    a=p.parse_args()
    if a.root:
        release(a.root,a.lock,a.node,a.request,a.out,a.previous)
    else:
        collect(a.out)
