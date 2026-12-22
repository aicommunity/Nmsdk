"""Read the development presentation experiments. No training or assignment generation."""
import argparse
from contextlib import redirect_stdout
import io
import json
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import properties,sha
from TimeLearner.packet_project_reader import observation,read
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.areas import table,inspect_grid
from TimeLearner.limits import edges,sensitivity,history_probe,stream_trial
from TimeLearner.limits.transfer_trial import report

NAMES = ['p8a-A23Ea1','p8a-A23Ta1','p8a-A23Td1','p8a-D23Ea1','p8a-D23Ta1','p8a-D23Td1',
         'p8a-A23To1','p8a-D23To1','p8b-A23Ed1','p8b-A27Ta1','p8b-A23Ta2','p8b-D23Ed1',
         'p8b-D23Ta2','p8b-D27Ta1','p8b-D27Ta2']
BIN = '502a584138f6f5bbff4ffb092a6d0ff67cb07352f24f81e59e34b767b2e1ce63'


def local_ticks(arrivals,feedback):
    # All pairs, zero desired lead, 10 ms trace, 0.1 ms learning rate.
    return sum(2*((feedback-a)/200)*math.exp(-abs(feedback-a)/200) for a in arrivals)


def inspect(out):
    rows,diagnostics,paths,trials,local = [],[],[],[],[]
    unique = {}
    identity = {}
    for name in NAMES:
        folder = Path(name)
        fit = verify(folder)
        job = read(folder/'job.json')
        require(job['target']==[] and job['binary']==BIN and fit['target'],'wrong learner')
        evidence = json.loads(properties(folder/'project')['PacketEvidence'])
        usage = read(folder/'project/usage.json')
        changes = evidence['passes']
        count = len(changes[0]['observations'])
        require(changes[0]['purpose']=='initial','missing initial graph')
        row = dict(source=name,method=job['method'],target=' '.join(map(str,fit['target'])),rule=fit['rule'],
                   plastic=int(job['calibration']['plastic']),family=job['baseline'],success=int(fit['success']),
                   passes=len(changes),edits=evidence['edits'],selected=evidence['selected'],
                   search=evidence['presentations'],final_windows=fit['windows'],
                   total=evidence['presentations']+fit['windows'],cpu=usage['cpu'],wall=fit['wall'],
                   max_rss_kib=usage['rss_kib'],low=fit['measurement']['low'],high=fit['measurement']['high'],
                   threshold=fit['threshold'],graph_source='')
        for i,stage in enumerate(changes):
            req = stage['request']
            pos = [o for o in stage['observations'] if o['label']=='accept']
            require(len(stage['observations'])==count,'unpaired panels')
            if job['method']=='A':
                layout=req['unit_links']
                require(len(layout)==4 and layout[-1]==40,'anchor')
                for k in range(3):
                    pairs = [(o['arrivals'][k],o['arrivals'][3][-1]) for o in pos]
                    increments = [local_ticks(a,z) for a,z in pairs]
                    step = sum(increments)/len(pos)
                    delta = sum(z-a[k] for a,z in pairs)/len(pos)
                    require(abs(delta-stage['mean_error'][k])<1e-10 and
                            abs(step-stage['local_increment'][k])<1e-10,'local or managed update')
                    self_step=''
                    if i==evidence['selected'] and fit['success']:
                        model = json.loads(properties(folder/'project')['PacketModel'])
                        self_step=sum(local_ticks(o['arrivals'][k],model['confirmed_events'][j][0])
                            for j,o in enumerate(stage['observations']) if o['label']=='accept')/len(pos)
                    local.append(dict(source=name,trial=i,path=k+1,events=stage['local_events'][k],
                                      positive=len(pos),managed=delta,reference=step,receiver=self_step,
                                      constant_rate_estimate=math.ceil(abs(delta/step)) if step*delta>0 else None))
                electrical=req['synapse_ohms']
            else:
                layout = [req['tip'],req['length'],req['site']]
                electrical = [req['middle_scale'],req['distal_scale'],req['resistance']]
            trials.append(dict(source=name,trial=i,decision=stage['purpose'],presented=(i+1)*count,
                              positions=' '.join(map(str,layout)),parameters=' '.join(map(str,electrical)),
                              score=stage['score'],retained=int(i==evidence['selected'])))
        if fit['success']:
            files = folder/'project/network'
            key = tuple(sha(files/f) for f in ('Model_00.xml','Parameters_00.xml','connections.json'))
            identity[name]=key
            if key not in unique:
                results,measured=inspect_grid(folder,fit)
                unique[key]=name,results
                diagnostics.extend(measured)
            parent,results=unique[key]
            if parent!=name and (Path('grid')/name).exists():
                result,measured=inspect_grid(folder,fit)
                require(all(result[x]==results[x] for x in ('positive','negative','false','hit','accept','reject')),
                        'same geometry with inconsistent response')
                diagnostics.extend(measured)
            row.update(results,graph_source=parent)
        rows.append(row)
    for method in 'AD':
        normal,no_center = ['p8a-'+method+'23T'+v+'1' for v in 'ao']
        require(identity[normal]==identity[no_center],'different graphs without center')
        require([20,273,430,520] not in [r['ticks'] for r in read(Path(no_center)/'job.json')['calibration']['rows']],
                'target leak')
    for folder,job in [('cold8-A23Ea1','p8a-A23Ea1'),('cold8-A23Ta1','p8a-A23Ta1'),
                       ('cold8d-D23Ta1','p8a-D23Ta1')]:
        root = Path(folder)
        obs,model,_,_ = observation(root/'project',root/'job.json')
        require(model['sha256']==verify(Path(job))['model'],'changed model on cold start')
        for x,t in zip(obs,read(root/'job.json')['inputs']['windows']):
            spikes = [k for k,y in enumerate(x.output) if y and (not k or not x.output[k-1])]
            require(len(spikes)==int(t==[20,273,430,520]),'wrong cold response')
            paths.append(dict(source=job,inputs=' '.join(map(str,t)),events=' '.join(map(str,spikes))))
    repeats = []
    for replica in ('checka-A23Ea1','checkb-A23Ta1','checkb-D23Ea1'):
        source = 'p8a-'+replica.split('-')[1]
        original,actual = verify(Path(source)),verify(Path(replica))
        require(actual['node']==12 and original['node']!=12 and
                all(original[k]==actual[k] for k in ('binary','target','success','measurement','model',
                    'threshold','windows','observations','signal')), 'different training on node 12')
        repeats.append(dict(source=source,original=original['node'],repeat=actual['node'],
                            wall=actual['wall'],success=int(actual['success']),windows=actual['windows'],
                            signal=actual['signal'],model=actual['model']))
    for file,data in [('fit',rows),('changes',trials),('feedback',local),('verified',diagnostics),
                      ('cold',paths),('replay',repeats)]:
        table(out/(file+'.csv'),data)
        print(file,len(data),flush=True)


def check_extra(out):
    for tag,fn,opts in [('edge',edges.evaluate,{}),('hist',history_probe.measure,dict(stage='start')),
                        ('var',sensitivity.measure,dict(series='initial')),
                        ('extra',sensitivity.measure,dict(series='extend')),
                        ('step',sensitivity.measure,dict(series='step')),
                        ('fine',sensitivity.measure,dict(series='fine')),
                        ('flow',stream_trial.measure,dict(seconds=20,seed=22122026,modes=['mixed']))]:
        rows=[]
        for method in 'AD':
            a=argparse.Namespace(source=Path('p8a-'+method+'23Ta1'),output=Path('p8'+tag+'-'+method+'23T'),
                                 binary_sha=BIN,exe=None,jobs=1,loader=[],**opts)
            with redirect_stdout(io.StringIO()):
                current=list(fn(a))
                report(a,current)
            rows.extend(current)
        if tag=='flow':
            require(len({x['design'] for x in rows})==1,'different stream')
        table(out/(tag+'.csv'),rows)
        print(tag,len(rows),flush=True)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--extra',action='store_true')
    a = p.parse_args()
    a.out.mkdir()
    inspect(a.out)
    if a.extra:
        check_extra(a.out)
