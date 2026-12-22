"""Re-read stage 2 archives without running the simulator. Run from the extracted root."""
import csv
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.packet_project_reader import observation, read
from TimeLearner.packet_project_worker import sha,properties
from TimeLearner.common_temporal_comparison import require,physical_events
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.plain_trial import check_graph, trace
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.protocol import classify,score


def check_run(method,tag,ref,variant,indices,node):
    source = Path('export'+tag+'-'+method+'-'+variant)
    target = Path('plain'+tag+'-'+method)
    reference = Path('cold'+ref+'-'+method+'-'+variant)
    fit = verify(source)
    raw = read(reference/'job.json')
    rows,model,_,_ = observation(reference/'project',reference/'job.json')
    require(fit['node']==node==raw['node'] and fit['rule']==variant
            and fit['method']==method==raw['method'] and fit['success']
            and properties(source/'project')['PacketModel']==raw['model']
            and fit['model']==model['sha256'],'training or reference identity')
    expected = 30001 if tag=='2' else 1600
    template = Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+method)
    pids = set()
    signatures = set()
    for i in indices:
        case = target/('case'+str(i))
        x = raw['inputs']['windows'][i]
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)/case.name
            assemble(source/'project/network',x,output,template)
            require(read(case/'origin.json')==read(output/'origin.json'),'unexpected graph origin')
            for name in ('Model_00.xml','Parameters_00.xml','Project.ini','Interface.xml'):
                require(sha(case/'before0'/name)==sha(output/name),'changed original input '+name)
        distance,label = classify(raw['target'],x,variant)
        events = physical_events(rows[i],x,model['threshold'])
        require(score(label,520,events)['correct'],'incorrect control response')
        for k in range(2):
            snapshot = case/('before'+str(k))
            info = read(snapshot/'result.json')
            signature = check_graph(snapshot,model,method)
            signatures.add(signature)
            recording = snapshot/'trace.csv'
            require(info['pid'] not in pids and b'Project saved' in (snapshot/'console.log').read_bytes(),
                    'process isolation or save')
            pids.add(info['pid'])
            require(info['index']==i and info['attempt']==k and info['method']==method and
                    info['samples']==expected and info['model']==fit['model'] and info['binary']==fit['binary']
                    and signature==info['graph'] and x==info['ticks'] and info['recording']==sha(recording)
                    and events==info['events']==trace(recording,rows[i],expected),'recording mismatch')
            if k:
                require(info['recording']==sha(case/'before0/trace.csv'),'changed raw recording')
        require(check_graph(case,model,method)==signature and len(signatures)==1,'changed graph')
        with recording.open() as f:
            data = csv.reader(f)
            head = next(data)
            prefix = [next(data) for _ in range(1600)]
        result = dict(tag=tag,node=node,method=method,variant=variant,model=fit['model'],graph=signature,
                      ticks=x,distance=distance,label=label,events=events,samples=expected,attempts=2,
                      recording=info['recording'],binary=fit['binary'])
        print(json.dumps(result,sort_keys=True))
        yield signature,fit['model'],fit['signal'],x,events,head,prefix


def main():
    for method,host in [('D',11),('A',4)]:
        base = list(check_run(method,'2','1','exact',[0,1],17))
        suffix = 'n'+str(host)
        require(base==list(check_run(method,'2'+suffix,'1'+suffix,'exact',[0,1],host)),
                'signals or graph changed between hosts')
        list(check_run(method,'T','2','tolerant',[0,2,3],17))


if __name__=='__main__':
    main()
