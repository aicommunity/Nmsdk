"""Paired, retrospective extension of the frozen D424 C27 model."""
from pathlib import Path
import json
import sys
from .compare_displaced import M, repeated
from .compare_packet_families import native
from .packet_family_study import require, read, sha, sealed, training, digest, job, write, check_run
from .threshold_tolerance import process

AXON=('A-S','A-RC','A-full','A-coupled')


def identity(folder,original,hashes):
    require(hashes and all(hashes.get('C27/'+p)==sha(folder/p) for p in original),
            'training or cold recording changed')


def audit(root,issue=False):
    first=root.parent/'C27'
    old=root.parent/'D424'
    folder=root/'C27'
    d=read(root/'declaration.json')
    require(d['first']==sha(first/'manifest.json') and d['frozen']==sha(old/'manifest.json')
            and d['protocol']==sha(root/'protocol.txt') and d['case']=='C27'
            and d['parts']==['part0','part1','part2'] and d['method']==M,'wrong repeat')
    require(sealed(first)==sealed(folder)==sealed(old/'C27'),'population')
    hashes=read(old/'manifest.json')
    prior={p[4:] for p in hashes if p.startswith('C27/')}
    identity(folder,prior,hashes)
    require(not any(M+'-part' in p or p.endswith('result.json') for p in prior),'previous test')
    x=read(folder/M/'training.json')
    require(not x['error'] and x['released']<d['start'] and
            digest(training(folder,M))==digest({k:v for k,v in x.items() if k!='released'}),
            'frozen model')
    require(x['evidence']['selected_baseline']==18 and x['proof']['threshold']==d['threshold']
            and d['graph']==x['proof']['graph'],'changed solution')
    plan={p:job(folder,M,p,x) for p in d['parts']}
    if issue:
        require({str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file()}==prior,
                'not a fresh extension')
        for p,q in plan.items():
            write(folder/M/(M+'-'+p+'.json'),q)
    else:
        for p in plan:
            usage=check_run(folder,M,p,x)[2]
            require(usage['start']>=d['start']-10,'premature test')
    return d


def compare(root,tmp):
    d=audit(root)
    folder=root/'C27'
    first=root.parent/'C27'
    d=dict(d,design=sealed(first)[0]['design'])
    q=repeated(folder,tmp,'C27')
    model=q['model']
    require(model['threshold']==d['threshold'] and q['graph']==d['graph'],'model')
    tol,inputs=process(folder,M,tmp,d)
    require(inputs and abs(tol['low']-q['free_negative'])<1e-10,'peak')
    q['tolerance']=tol
    q['recognition_cpu_us']=sum(round(c['cpu']*1e6) for c in read(folder/M/'result.json')['costs'][:3])
    hashes=read(first/'manifest.json')
    for m in ['D-S','D-RC','D-full',*AXON]:
        item=q['comparison'][m]
        require(sha(first/m/'training.json')==hashes[m+'/training.json'],'original model')
        if m not in AXON:
            require(item.get('error') and not (first/m/'result.json').exists(),'failed baseline')
            continue
        require(sha(first/m/'result.json')==hashes[m+'/result.json'],'original result')
        a,rows=native(first,m)
        margin,same=process(first,m,tmp,d)
        require(same==inputs and len(rows)==len(inputs),'paired inputs')
        item.update(cpu=a['cpu'],tolerance=margin,settings=a['request'])
    return q


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
