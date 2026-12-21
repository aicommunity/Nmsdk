"""Confirm C16R response to its original middle pair. Never score the probe."""
from pathlib import Path
import json
import sys
import time
from .common_temporal_comparison import packet, measure
from .common_temporal_allocation import middle_controls
from .packet_family_study import require, observation, read, write, sealed, sha, digest
from .guard_c17r import check_usage

NODES={'D-gap':4,'A-sync':11}


def protocol(root):
    c,d,h=sealed(root.parent/'C16R')
    probe,=middle_controls(d.target.ticks)
    require(probe.ticks==(20,225,265,520) and probe not in d.test+d.calibration,'probe')
    require(probe in sealed(root.parent/'C27')[2],'not reserved')
    return dict(design=c['design'],sealed=c['sealed'],ticks=list(probe.ticks),nodes=NODES,
                reader=sha(Path(__file__)),prediction={'D-gap':True,'A-sync':False})


def job(root,m,reg):
    f=root.parent/'C16R'/m
    fit=read(f/'training.json')
    result=read(f/'result.json')
    previous=read(f/(m+'-cold.json'))
    require(result['cold_equal'] and result['complete'] and fit['released']<reg['time']
            and result['admission']==digest(fit['proof']) and result['protocol']==reg['design']
            and not previous['train'] and previous['model']==fit['model'],'changed model')
    return dict(previous,node=NODES[m],phase='guard',start=0,limit=1200,inputs=[reg['ticks']])


def issue(root):
    folder=root/'development/C16'
    folder.mkdir()
    reg=dict(protocol(root),time=time.time())
    write(folder/'declaration.json',reg)
    for m in NODES:
        (folder/m).mkdir()
        write(folder/m/(m+'-guard.json'),job(root,m,reg))


def verify(root):
    folder=root/'development/C16'
    reg=read(folder/'declaration.json')
    require(dict(protocol(root),time=reg['time'])==reg,'changed protocol')
    out={}
    for m in NODES:
        path=folder/m/(m+'-guard')
        cost=check_usage(path,job(root,m,reg))
        require(cost['start']>=reg['time']-10,'premature issue')
        rows,_,_,graph=observation(path,path.with_suffix('.json'))
        fit=read(root.parent/'C16R'/m/'training.json')
        model=json.loads(fit['model'])
        require(len(rows)==1 and rows[0].threshold==model['threshold'] and graph==fit['proof']['graph'],'graph')
        z=measure(rows[0],packet(tuple(reg['ticks'])),graph,rows[0].threshold)
        out[m]=dict(spikes=z['spikes'],peak=max(z['before'],z['after']),ticks=reg['ticks'],
                    binary=cost['binary'],threshold=model['threshold'],graph=graph,cpu=cost['cpu'])
    return out


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
