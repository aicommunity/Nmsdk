"""Audit development-only first fits, cold inputs and cross-host replication."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.packet_project_reader import observation, read
from TimeLearner.packet_project_worker import sha,properties
from TimeLearner.common_temporal_comparison import require,physical_events
from TimeLearner.limits.labelled_reader import verify,design
from TimeLearner.limits.protocol import classify,score


def cold(folder, source):
    task = folder/'job.json'
    cold, trained = read(task),read(source/'job.json')
    name = folder.name
    require(not cold['train'] and trained['train'] and cold['model'] and
            cold['model']==properties(source/'project')['PacketModel'] and
            read(folder/'source.json')['trained_on']==sha(source/'job.json') and
            all(cold[k]==trained[k] for k in ('baseline','method','calibration','target','binary')),
            'not the frozen fit')
    seen = {tuple(x['ticks']) for x in design(trained)[0]}
    rows,model,_,graph = observation(folder/'project',task)
    data = read(folder/'project/usage.json')
    require(data['pid']!=read(source/'project/usage.json')['pid'],'same process')
    ticks = cold['inputs']['windows']
    require(ticks[0]==cold['target'] and len(rows)==len(ticks)==4,'control order')
    result = []
    for i,(row,t) in enumerate(zip(rows,ticks)):
        if i:
            require(tuple(t) not in seen,'reused test event')
            seen.add(tuple(t))
        distance,label = classify(cold['target'],t,cold['calibration']['rule'])
        spikes = physical_events(row,t,model['threshold'])
        result.append(dict(ticks=t,distance=distance,label=label,spikes=spikes,
                           correct=score(label,520,spikes)['correct'],repeat=not i))
    require(result[0]['spikes']==model['confirmed_events'][0],'cold target mismatch')
    return dict(name=name,source=source.name,graph=graph,model=model['sha256'],node=cold['node'],
                signal=data['raw'][0]['sha'],observations=result)


def main():
    pairs = [('l1','A-exact'),('l1','D-exact'),('l1','A-tolerant'),('l1','D-tolerant'),
             ('l2','A-tolerant'),('l2','D-tolerant'),('l3','A-rc'),('l3','D-rc')]
    for prefix,suffix in pairs:
        directory = Path(prefix+'-'+suffix)
        fit = verify(directory)
        if prefix=='l1':
            node = 4 if suffix.startswith('A') else 11
            repeat = verify(Path(prefix+'n'+str(node)+'-'+suffix))
            require(repeat['node']==node and fit['node']==17 and all(repeat[k]==fit[k] for k in fit
                    if k not in ('node','wall','name')),'training changed on another host')
        print(json.dumps(fit,sort_keys=True))
        if fit['success'] and prefix!='l3':
            recorded = cold(Path('cold'+prefix[1:]+'-'+suffix),directory)
            if prefix=='l1':
                again = cold(Path('cold1n'+str(node)+'-'+suffix),Path('l1n'+str(node)+'-'+suffix))
                require(again['node']==node and recorded['node']==17 and
                        all(again[k]==recorded[k] for k in ('signal','graph','model','observations')),
                        'cold recognition changed on another host')
            print(json.dumps(recorded,sort_keys=True))


if __name__=='__main__':
    main()
