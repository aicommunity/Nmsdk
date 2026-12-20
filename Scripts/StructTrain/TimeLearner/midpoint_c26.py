"""One prespecified midpoint on C26. No fit or threshold changes."""
import time
import sys
import json
from pathlib import Path
from .common_temporal_comparison import packet, measure
from .common_temporal_allocation import training_controls,early_probes,middle_controls
from .packet_family_study import require, observation, read, write, sealed, sha, digest
from .guard_c17r import check_usage

NODES={'D-first':4,'A-coupled':11}


def protocol(root):
    c,d,h=sealed(root)
    t=d.target.ticks
    x=(t[0],(t[1]+t[2])//2,t[2],t[3])
    require(x==(20,147,214,520),'wrong target')
    prior=set((*h,*d.calibration,*d.test,*training_controls(t),*early_probes(t),*middle_controls(t)))
    require(packet(x) not in prior,'previously used')
    return dict(design=c['design'],sealed=c['sealed'],ticks=list(x),nodes=NODES,
                reader=sha(Path(__file__)),prediction={'D-first':True,'A-coupled':False},
                role='Exploratory: chosen after false response at 153. No primary scores changed.')


def job(root,m,reg):
    f=root/m
    fit=read(f/'training.json')
    result=read(f/'result.json')
    previous=read(f/(m+'-cold.json'))
    require(result['cold_equal'] and result['complete'] and fit['released']<reg['time']
            and result['admission']==digest(fit['proof']) and result['protocol']==reg['design']
            and not previous['train'] and previous['model']==fit['model'],'changed model')
    return dict(previous,node=NODES[m],phase='guard',start=0,limit=1200,inputs=[reg['ticks']])


def issue(root,folder):
    folder.mkdir()
    reg=dict(protocol(root),time=time.time())
    write(folder/'declaration.json',reg)
    for m in NODES:
        (folder/m).mkdir()
        write(folder/m/(m+'-guard.json'),job(root,m,reg))


def verify(root,folder):
    reg=read(folder/'declaration.json')
    require(dict(protocol(root),time=reg['time'])==reg,'changed protocol')
    out={}
    for m in NODES:
        params=job(root,m,reg)
        path=folder/m/(m+'-guard')
        cost=check_usage(path,params)
        require(cost['start']>=reg['time']-10,'premature issue')
        rows,_,_,graph=observation(path,path.with_suffix('.json'))
        fit=read(root/m/'training.json')
        model=json.loads(fit['model'])
        require(len(rows)==1 and rows[0].threshold==model['threshold'] and graph==fit['proof']['graph'],'graph')
        z=measure(rows[0],packet(tuple(reg['ticks'])),graph,rows[0].threshold)
        out[m]=dict(spikes=z['spikes'],peak=max(z['before'],z['after']),ticks=reg['ticks'],
                    binary=cost['binary'],threshold=model['threshold'],graph=graph,cpu=cost['cpu'])
    return out


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
