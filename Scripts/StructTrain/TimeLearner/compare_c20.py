"""Audit C20 from training records alone. Full allocation audit only at the reader."""
from pathlib import Path
import json
import subprocess
import sys
from .allocate_c20 import BINARY, METHODS, verify, forecast, scheduled
from .controls_c20 import verify as controls
from .probe_c20 import equal_potential, verify as probe
from .compare_c16 import pair_ticks, projection
from .compare_c17 import check_prediction
from .compare_packet_families import native
from .compare_packet_restricted import table
from .common_temporal_comparison import digest, packet
from .common_temporal_allocation import training_controls, middle_controls
from .packet_family_study import (FAMILIES, check_pair, settings, properties, read, require, sha)

COMMITMENT='6f13de4d2a6721dfba27cca9fa8af8ac8229ae82f6fe8a2c7424239cf7457c8f'


def failure(root,m,target,cal,pred):
    folder=root/m
    run=folder/(m+'-train')
    file=run.with_suffix('.json')
    a=read(folder/'training.json')
    require(set(p.name for p in folder.iterdir())=={run.name,file.name,'training.json'}
            and 'released' not in a and a['error'] and 'model' not in a,'unexpected release')
    job=read(file)
    require(job==dict(binary=BINARY,target=list(target.ticks),method=m[0],phase='train',
                      robust=True,baseline=FAMILIES[m.split('-')[1]],calibration=cal,inputs=[],
                      model='',train=True,node=17,limit=3600 if m[0]=='D' else 2100),'training job')
    before,after=read(run/'initial.json'),properties(run)
    usage=read(run/'usage.json')
    require(usage['task']==sha(file) and usage['code']==0 and usage['node']==17 and usage['binary']==BINARY
            and usage['initial']==sha(run/'initial.json') and usage['parameters']==sha(run/'Parameters_00.xml')
            and usage['start']>=read(root/'experiment.json')['start']-10
            and usage['wall']<=job['limit']+2,'project integrity')
    for s in (before,after):
        component='NNeuronAxoneTimeLearner' if m[0]=='A' else 'NNeuronTimeLearnerBranch'
        require(s['component']==component and s['PacketMode']==s['PacketRobustness']=='1' and
                s['PacketBaseline']==str(job['baseline']) and not s['PacketModel'],'component')
        for k in ('Target','Calibration','Inputs'):
            require(json.loads(s['Packet'+k])==job[k.lower()],'inputs')
    ev=json.loads(after.get('PacketEvidence') or '{}')
    require(before['IsNeedToTrain']=='1' and after['IsNeedToTrain']=='0' and after['PacketPhase']=='Failed'
            and after['PacketError']==a['error'] and int(after['PacketWindows'])==a['windows']
            and not after['PacketResponses'] and ev==a['evidence'] and
            usage['cpu']==a['cpu'] and usage['wall']==a['wall'],'native failure')
    r=dict(error=a['error'],training_windows=a['windows'],train_cpu=a['cpu'],train_wall=a['wall'],
           admitted=False,observed=0,fp=None)
    if a['windows']:
        require(a['windows']==2,'pair length')
        settings(m,ev,pred)
        pair=check_pair(run,usage,ev,target)
        require(digest(pair)==digest(a['pair']),'recorded pair')
        r.update(pair=pair,peak_ticks=pair_ticks(run,pair),request=ev['request'],
                 same_potential=equal_potential(run))
    else:
        require(not usage['raw'],'unexpected trace')
    check_prediction(pred,r)
    return r


def transitions(root,tmp,target):
    data=' '.join(map(str,target.ticks))+'\n'
    require(data==(root/'train.in').read_text(),'target')
    out=subprocess.check_output([tmp/'diagnose_c20_stem'],text=True,input=data,timeout=240)
    require(out==(root/'correction.txt').read_text() and out.startswith((root/'starts.txt').read_text())
            and out.startswith((root/'stem.txt').read_text()),'stem replay')
    lines=out.splitlines()
    initial=[list(map(int,x.split())) for x in lines[:8]]
    corrected=[list(map(int,x.split())) for x in lines[9:]]
    require([r[2:6] for r in initial]==[list(p.ticks) for p in [target,*training_controls(target.ticks)]]
            and [r[0] for r in initial if r[1]]==[0,5] and
            [r[0] for r in corrected if r[1]]==[0,4],'collision location')
    measured=probe(root)
    require([initial[i][6:10] for i in [0,5]]==measured['starts'] and
            [initial[i][10:] for i in [0,5]]==measured['ends'],'measured transitions')
    return dict(original=initial,proposal=list(map(float,lines[8].split()[1:])),
                adjusted=corrected,measurement=measured)


def compare(root,tmp):
    folder=root/'sealed'
    require(sha(folder/'commitment.json')==COMMITMENT,'allocation changed')
    c=read(folder/'commitment.json')
    d=read(root/'declaration.json')
    require(digest(d)==c['declaration'] and d['name']=='C20' and d['binary']==BINARY and
            d['comparisons']==list(METHODS),'protocol')
    for f,h in d['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==h,'frozen reader')
    for f in ('train','calibration'):require(sha(folder/(f+'.json'))==c[f],'training panel')
    target=packet(tuple(read(folder/'train.json')['expected_source_ticks']))
    cal=[q['expected_source_ticks'] for q in read(folder/'calibration.json')]
    require(cal[0]==list(target.ticks) and len(cal)==17,'calibration identity')
    pred=read(root/'prediction.json')
    exp=read(root/'experiment.json')
    require(exp['methods']==scheduled(pred)==list(METHODS) and exp['binary']==BINARY and
            exp['design']==c['design'] and exp['sealed']==c['sealed'],'schedule')
    guard=read(root/'guard/plan.json')
    require(guard['diagnostic']==sha(root/'prediction.json') and
            guard['ticks']==list(middle_controls(target.ticks)[0].ticks) and
            len(list((root/'guard').iterdir()))==1,'no guard without admission')
    results={m:failure(root,m,target,cal[1:],pred[m]) for m in METHODS}
    if (folder/'allocation.json').exists():
        require(verify(root,root.parent/'C19')==31 and forecast(root,tmp)==pred,'restricted verification')
        for m in METHODS:
            r,rows=native(root,m)
            require(not rows and r['error']==results[m]['error'],'reader disagreement')
    else:
        require(not list(root.rglob('*.closed')) and not list(root.rglob('allocation.json')),'private files')
    prior=controls(root/'open',root.parent,tmp)
    require(prior==read(root/'open/results.json'),'D330 and A271')
    steps=projection(tmp,target.ticks)
    require(all(s['gap']<0 for s in steps),'positive projection')
    x=transitions(root,tmp,target)
    for m in ['A-S','A-RC','A-sync','A-joint']:
        r=results[m]
        require(r['same_potential'] and r['pair']['gap']==0 and
                list(r['pair']['control'])==x['measurement']['inputs'][1],'training pair')
    table([[m,r['error'],r['training_windows'],r.get('pair',{}).get('gap'),r.get('peak_ticks'),
            r['train_cpu'],r['train_wall'],r['admitted'],r['observed'],r['fp']]
           for m,r in results.items()],tmp/'comparison.csv',
          'method error windows gap peak_ticks cpu wall admitted test_windows false_positives'.split())
    table([[i+1,*s.values()] for i,s in enumerate(steps)],tmp/'projection.csv',['step',*steps[0]])
    return dict(design=c['design'],sealed=c['sealed'],target=target.ticks,results=results,
                controls=prior,projection=steps,stem=x,admitted=0,test_windows=0)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
