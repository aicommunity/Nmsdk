"""Known C17. Finer structural steps, with fixed synapse resistance."""
import json
from pathlib import Path
import subprocess
import sys
from . import guard_c20
from .packet_family_study import require, read, sha, sealed, observation, measure, packet
from .compare_packet_families import native
from .compare_c16 import windows,groups
from .compare_c16r import changed
from .paired_reserve import distances

BINARY='7e5e0a89a64669b088635d21f67d02de96363e8822bff1c9efb529ad5f7f5e9f'
M='D-half'
NODES={M:11}


def axon(root):
    parent=root.parent/'C17R/A-joint'
    old=read(parent/'A-joint-cold.json')
    fit=read(parent/'training.json')
    require(old['model']==fit['model'] and not old['train'],'saved axon')
    q={}
    for name,node in [('A-joint',11),('A-middle',4)]:
        base=root/'compat'/name
        job=base.with_suffix('.json')
        spec=dict(old,binary=BINARY,node=node)
        if node==4:spec.update(phase='guard',start=0,inputs=[[20,402,442,520]])
        usage=read(base/'usage.json')
        require(read(job)==spec and usage['node']==node and usage['code']==0 and
                usage['task']==sha(job) and usage['initial']==sha(base/'initial.json') and
                usage['parameters']==sha(base/'Parameters_00.xml') and usage['binary']==BINARY
                and usage['wall']<=spec['limit']+2,'project')
        rows,model,_,graph=observation(base,job)
        require(len(rows)==1 and model==json.loads(old['model']) and graph==fit['proof']['graph'],'graph')
        result=measure(rows[0],packet(tuple(spec['inputs'][0])),graph,model['threshold'])
        q[name]=dict(spikes=result['spikes'],peak=max(result['before'],result['after']),
                     cpu=usage['cpu'],ticks=spec['inputs'][0])
        if node==11:
            w,=windows(base)
            ref,=windows(parent/'A-joint-cold')
            require(ref==w,'saved output')
            q[name].update(equal_bytes=len(w))
    return q


def prior_guards(root):
    controls={}
    for m,path in [('D-RC','C26/development/D367/C17'),('D-full','C17/guard/D-full')]:
        run=root.parent/path/(m+'-guard')
        job=run.with_suffix('.json')
        spec=read(job)
        usage=read(run/'usage.json')
        saved=read(root.parent/'C17'/m/'training.json')
        require(spec['model']==saved['model'] and not spec['train'] and
                spec['inputs']==[[20,402,442,520]] and usage['code']==0 and
                usage['task']==sha(job) and usage['parameters']==sha(run/'Parameters_00.xml') and
                usage['initial']==sha(run/'initial.json') and usage['binary']==spec['binary'],'prior guard')
        rows,model,_,graph=observation(run,job)
        require(len(rows)==1 and model==json.loads(spec['model']) and graph==saved['proof']['graph'],'graph')
        result=measure(rows[0],packet(tuple(spec['inputs'][0])),graph,model['threshold'])
        controls[m]=dict(spikes=result['spikes'],threshold=model['threshold'],
                         peak=max(result['before'],result['after']),ticks=spec['inputs'][0])
    return controls


def verify(root,tools):
    folder=root/'C17'
    old=root.parent/'C17'
    decl=read(root/'declaration.json')
    require(decl['binary']==BINARY and decl['source']==sha(root/'source.tar')
            and decl['protocol']==sha(root/'protocol403.txt') and
            decl['previous']==sha(root.parent/'D400/struct402.txt'),'protocol')
    require(sealed(folder)==sealed(old)==sealed(root.parent/'C17R') and
            read(folder/M/(M+'-train.json'))==dict(read(old/'D-S/D-S-train.json'),baseline=15,binary=BINARY)
            and read(folder/'prediction.json')==decl['prediction'],'same panels')
    r,rows=native(folder,M)
    rows=[dict(z,ticks=list(z['ticks'])) for z in rows]
    require(len(rows)==33 and r['training_windows']==51,'not admitted')
    r['guard']=guard_c20.verify(folder,M,NODES)
    q=r['request']
    level=r['model']['threshold']
    header=[q[k] for k in ('site','length','direction','moved')]+[level]
    items=[*rows,r['guard']]
    raw=''.join(' '.join(map(str,v))+'\n' for v in [header,*[x['ticks'] for x in items]])
    calc=subprocess.check_output([tools/'replay_half'],input=raw,text=True,timeout=240)
    free=[]
    for x,line in zip(items,calc.splitlines(),strict=True):
        tick,peak,k=line.split()
        require(int(tick)==(x['spikes'] or [-1])[0],'first crossing')
        if not x['spikes']:require(abs(x['peak']-float(peak))<1e-10,'silent peak')
        free.append(float(peak))
    target,=[z for z in rows if z['kind']=='target']
    r.update(fp_inputs=[z['ticks'] for z in rows if z['kind']!='target' and z['spikes']],
             false_by_group=groups(rows),onsets=target['spikes'],free=free)
    if not r['fp_inputs'] and len(r['onsets'])==1 and r['onsets'][0]>=520:
        r['distances']=distances(folder,M,[z['ticks'] for z in rows])
    comparisons={}
    for m in ('D-S','D-RC','D-full','A-joint'):
        previous=root.parent/'C17R' if m=='A-joint' else old
        before=read(previous/'summary.json')['results'][m]
        if before['error']:
            comparisons[m]=dict(error=before['error'])
            continue
        prev=read(previous/m/'result.json')
        require(prev['complete'] and prev['cold_equal'] and
                prev['protocol']==read(previous/'experiment.json')['design'] and
                prev['false_positives']==before['fp'],'old score')
        comparisons[m]=changed(prev['classified'],rows)
    return dict(result=r,changes=comparisons,axon=axon(root),prior_guards=prior_guards(root))


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
