"""Audit open structural decisions against identical training panels and frozen measurements."""
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.labelled_reader import bounds, verify, properties, require, sha
from TimeLearner.limits.protocol import score
from TimeLearner.packet_project_reader import observation
from TimeLearner.common_temporal_comparison import physical_events


def read(path):
    return json.loads(path.read_bytes())


def inspect(path, folder, steps, approximate=False):
    f = verify(path,allow_approximate=approximate)
    props = properties(path/'project')
    e = json.loads(props['PacketEvidence'])
    obs = f['observations']
    training = [r for r in obs if r['role']=='train']
    for i,trial in enumerate(e['passes']):
        b = bounds(training,trial['observations'])
        req = trial['request']
        steps.append(dict(source=path.as_posix(),index=i,selected=int(i==e['selected']),
                          purpose=trial['purpose'],score=trial['score'],gap=b['high']-b['low'],
                          negative=training[b['lower_row']]['ticks'],positive=training[b['upper_row']]['ticks'],
                          graph=json.dumps(req,sort_keys=True,separators=(',',':'))))
    out = dict(source=path.as_posix(),node=f['node'],binary=f['binary'],signal=f['signal'],
               model=f['model'],rule=f['rule'],target=f['target'],strict=int(f['success'] and not approximate),
               approximate=int(approximate),passes=len(e['passes']),presentations=e['presentations'],
               windows=f['windows'],wall=f['wall'],selected=e['selected'],threshold=f['threshold'],
               train_gap=f['train']['high']-f['train']['low'],
               measured_gap=f['measurement']['high']-f['measurement']['low'])
    if f['success']:
        m = json.loads(props['PacketModel'])
        scores = [score(r['label'],520,x) for r,x in zip(obs,m['confirmed_events'])]
        out.update(missed=sum(s['missed'] for s in scores),false=sum(s['false_response'] for s in scores),
                   early=sum(bool(s['early']) for s in scores),repeated=sum(s['repeated'] for s in scores),
                   late=sum(bool(s['late']) for s in scores))
        if approximate:
            try:
                verify(path)
            except Exception as exc:
                require('no strict admission' in str(exc),'wrong rejection')
            else:
                raise ValueError('approximate model admitted')
        grid = folder/'maps'/path.name
        if not approximate and (f['method']=='D' or path.name in ('G06stem','G07stem')):
            def replay(script,*args):
                subprocess.run([sys.executable,'-B',Path(__file__).with_name(script+'.py'),path,grid,*args],
                               check=True,stdout=subprocess.DEVNULL)
            replay('fixed_grid')
            s = read(grid/'summary.json')
            require(s['seen_errors']==0,'development misclassification')
            out.update(map_missed=s['positive']-s['counts'].get('accept_hit',0),
                       map_false=s['false'],positive=s['positive'],negative=s['negative'],
                       margin=s['fixed_margin'],map_gap=s['high']-s['low'])
            if folder.name!='before':
                replay('grid_probe',folder/'probes'/path.name)
        if f['method']=='A' and folder.name=='arbor':
            cold = path.with_name(path.name+'cold')
            job = read(cold/'job.json')
            require(not job['train'] and job['model']==props['PacketModel'] and job['binary']==f['binary'] and
                    read(cold/'source.json')['trained_on']==sha(path/'job.json') and
                    read(cold/'project/usage.json')['pid']!=read(path/'project/usage.json')['pid'],'reload')
            rows,recovered,_,_ = observation(cold/'project',cold/'job.json')
            require(recovered==m and len(rows)==len(job['inputs']['windows']),'altered model')
            out['cold']=[(t,physical_events(r,t,m['threshold'])) for t,r in zip(job['inputs']['windows'],rows)]
    return out,e


def audit(mode, dest, points):
    dest.mkdir()
    folder=Path(mode)
    rows,steps=[],[]
    if mode=='structural':
        for name in ('G04','G07','G09','G10','G16'):
            ref=folder/'before'/(name+'DT3-base')
            path=folder/name
            old,source=inspect(ref,folder/'before',steps)
            new,m=inspect(path,folder,steps)
            rows.extend([old,new])
            require(read(ref/'job.json')['calibration']['rows']==read(path/'job.json')['calibration']['rows']
                    and old['target']==new['target'] and m['passes'][:old['passes']]==source['passes'],
                    'different starting point')
            if points and name in ('G07','G16'):
                another=folder/(name+'balanced')
                result,approx=inspect(another,folder,steps,True)
                require(m['passes']==approx['passes'] and m['bounds']==approx['bounds'] and
                        not new['strict'],'changed structure or strict decision')
                rows.append(result)
    elif mode=='arbor':
        for name in ('G05stem','G06lengths','G06stem','G07stem','G08stem'):
            path=folder/name
            ref=Path('models')/(name[:3]+'AE3-base')
            row,m=inspect(path,folder,steps)
            orig=verify(ref)
            initial=json.loads(properties(ref/'project')['PacketEvidence'])
            require(read(ref/'job.json')['calibration']['rows']==read(path/'job.json')['calibration']['rows']
                    and orig['target']==row['target'] and m['passes'][:2]==initial['passes'][:2],
                    'different starting point')
            row['old_strict']=int(orig['success'])
            if name in ('G06stem','G07stem'):
                current=verify(path)
                again=verify(folder/'repeats'/name)
                require({k for k in current if current[k]!=again[k]}=={'node','wall'},
                        'different independent training')
                row['repeat_node']=again['node']
            rows.append(row)
    else:
        raise ValueError(mode)
    table(dest/'steps.csv',steps)
    table(dest/'results.csv',rows)
    for r in rows:
        print(r['source'],r['strict'],r['measured_gap'],r.get('missed'),r.get('false'),
              r.get('map_missed'),r.get('map_false'),flush=True)


if __name__=='__main__':
    audit(sys.argv[1],Path(sys.argv[2]),'--points' in sys.argv[3:])
