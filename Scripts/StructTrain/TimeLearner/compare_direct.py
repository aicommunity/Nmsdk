"""D384. One repeat of C26. Two extra archived inputs remain outside the score."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from .compare_c17 import replay, check_prediction
from .compare_packet_families import native
from .compare_c21 import output
from .packet_family_study import require, read, write, sealed, sha, setup, observation, digest
from .common_temporal_comparison import packet, measure
from .guard_c17r import check_usage
from . import guard_c20

BINARY='fae3808dc7890ab8d324a3355ba8743d9f50f39cd41f7c7754051e925ec8ff74'
PARENT='9c32dd79dcb914bf9df60314ad1ca588fc836b71a98d34a0147fd52229ceca24'
METHOD='D-direct'
NODES={METHOD:11}


def forecast(parent,exe):
    j=read(parent/'D-S/D-S-train.json')
    require(j['train'] and not j['inputs'] and not j['model'] and len(j['calibration'])==16,'fit only')
    data=''.join(' '.join(map(str,row))+'\n' for row in [j['target'],*j['calibration']])
    raw=subprocess.check_output([exe,'D-direct'],input=data,text=True,timeout=240)
    pred=dict(line.split(' ',1) for line in raw.splitlines())
    require('accepted' in pred and pred['branch'].startswith('0 1 '),'no joint proposal')
    return {METHOD:pred}


def prepare(root,parent,binary,commits,tmp):
    c,d,_=sealed(parent)
    require(binary==BINARY and c['design']==PARENT,'source project')
    pred=forecast(parent,tmp/'check_direct')
    root.mkdir(mode=0o700)
    shutil.copytree(parent/'sealed',root/'sealed')
    write(root/'prediction.json',pred)
    write(root/'protocol.json',dict(known_target=True,binary=binary,commits=commits,
          design=c['design'],sealed=c['sealed'],parent=sha(parent/'manifest.json'),
          forecast=sha(root/'prediction.json'),gate='one fit, 12 paired iterations at most, no retuning',
          supplements=[[20,194,234,520],[20,147,214,520]],time=time.time(),
          prediction='One target discharge. No false response on the 32 old foils or either supplement.'))
    setup(root,binary,[METHOD])
    guard_c20.declare(root,NODES)


def midpoint(root):
    plan=read(root/'protocol.json')
    old=read(root.parent/'C27/development/midpoint/declaration.json')
    fit=read(root/METHOD/'training.json')
    r=read(root/METHOD/(METHOD+'-cold.json'))
    require(old['ticks']==plan['supplements'][1] and fit['released']>plan['time']
            and not r['train'] and r['model']==fit['model'],'changed midpoint')
    return dict(r,node=4,phase='guard',start=0,limit=1200,inputs=[old['ticks']])


def extra(root):
    guard_c20.issue(root,METHOD,NODES)
    p=root/'midpoint'/METHOD
    p.mkdir(parents=True)
    write(p/(METHOD+'-guard.json'),midpoint(root))


def inspect(root):
    path=root/'midpoint'/METHOD/(METHOD+'-guard')
    cost=check_usage(path,midpoint(root))
    rows,_,_,graph=observation(path,path.with_suffix('.json'))
    fit=read(root/METHOD/'training.json')
    require(graph==fit['proof']['graph'] and len(rows)==1 and cost['start']>=fit['released']-10,'midpoint')
    t=midpoint(root)['inputs'][0]
    z=measure(rows[0],packet(tuple(t)),graph,json.loads(fit['model'])['threshold'])
    return dict(ticks=t,spikes=z['spikes'],peak=max(z['before'],z['after']),cpu=cost['cpu'])


def verify(root,tmp):
    c,d,h=sealed(root)
    parent=root.parent/'C26'
    reg=read(root/'protocol.json')
    require((c,d,h)==sealed(parent) and c['design']==reg['design']==PARENT and
            c['sealed']==reg['sealed'] and reg['parent']==sha(parent/'manifest.json') and
            reg['known_target'] and reg['binary']==BINARY and reg['forecast']==sha(root/'prediction.json'),'parent')
    pred=forecast(parent,tmp/'check_direct')
    require(pred==read(root/'prediction.json') and read(root/'experiment.json')['binary']==BINARY,'forecast')
    r,rows=native(root,METHOD)
    check_prediction(pred[METHOD],r)
    require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'panel order')
    free=replay(root,tmp,METHOD,r,rows)
    r['guard']=guard_c20.verify(root,METHOD,NODES)
    require(r['guard']['ticks']==reg['supplements'][0],'changed guard')
    r['midpoint']=inspect(root)
    previous=read(parent/'D-first/result.json')
    require(previous['complete'] and previous['cold_equal'] and previous['protocol']==PARENT,'old run')
    pairs=list(zip(previous['classified'],rows,strict=True))
    require(all(a['ticks']==list(b['ticks']) for a,b in pairs),'different inputs')
    changes=[dict(ticks=a['ticks'],before=a['spikes'],after=b['spikes']) for a,b in pairs
             if a['spikes']!=b['spikes']]
    output(tmp,{METHOD:'C26R'},{METHOD:r},{METHOD:rows},{METHOD:free},rows)
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                results={METHOD:r},changes=changes)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
