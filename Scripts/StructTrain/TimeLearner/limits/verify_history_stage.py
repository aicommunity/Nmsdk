"""Check the transfer of four learning regimes on the same pair of unsplit recordings."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.stream_trial import measure,report,sha,require
from TimeLearner.limits.labelled_reader import properties,verify
from TimeLearner.limits.active_trial import read


def review(d):
    rows=[]
    records={}
    for tag in ['A04','D04']:
        source=d.parent/'teacher'/(tag+('-base' if tag=='D04' else '-train-active'))
        old=properties(source/'project')
        f=verify(source)
        for k in ('transfer','threshold','history','historyRC'):
            parent=source if k=='transfer' else d/(tag+'-'+k)
            v=verify(parent)
            require(v['success'] and v['target']==[20,231,472,520] and
                    v['binary']==f['binary'] and v['method']==f['method'],'wrong assignment')
            if k!='transfer':
                a=read(parent/'job.json')['calibration']['continuation']
                require(a['mode']==k and a['penalty']==1 and a['source']==old['PacketCalibration'] and
                        a['model']==json.loads(old['PacketModel']),'wrong continuation')
            state=json.loads(properties(parent/'project')['PacketModel'])
            graph=parent/'project/network'
            same=tag=='D04' and k=='history'
            if same:
                for nm in ['Model_00.xml','Parameters_00.xml','connections.json']:
                    require(sha(graph/nm)==sha(d/'D04-threshold/project/network'/nm),'different graph')
            for seed in [29004,29079]:
                name=tag if k=='transfer' else tag+'-'+('threshold' if same else k)
                saved=name if k=='transfer' and seed==29004 else 's'+str(seed)+name
                folder=d/saved
                if seed in records:
                    require(records[seed]==sha(folder/'mixed.json'),'unpaired schedule')
                records[seed]=sha(folder/'mixed.json')
                if same:
                    for x in [r for r in rows if r['method']==tag[0] and r['mode']=='threshold' and r['seed']==seed]:
                        rows.append(dict(x,mode=k,reused=1,model=v['model'],cpu=read(parent/'project/usage.json')['cpu']))
                    continue
                args=argparse.Namespace(source=parent,output=folder,binary_sha=f['binary'],exe=None,
                                        loader=[],modes=['mixed'],seconds=20,seed=seed,jobs=1)
                result=measure(args)
                report(args,result)
                for x in result:
                    details=read(folder/'mixed'/(x['policy']+'.json'))
                    latency=sorted(s-e for e,s in details['actual']['pairs'])
                    rows.append(dict(method=tag[0],mode=k,reused=0,seed=seed,model=v['model'],
                                    threshold=v['threshold'],graph=x['graph'],recording=sha(folder/'mixed/Signals/trace.csv'),
                                    cpu=read(parent/'project/usage.json')['cpu'],request=json.dumps(state['request'],sort_keys=True),
                                    rate01=int(x['per_s']<=.1),rate05=int(x['per_s']<=.5),
                                    recall=x['hit']/x['actual'],latency=latency,
                                    **{y:x[y] for y in ('policy','actual','hit','miss','extra','per_s','median_ms','max_ms',
                                                          'repeat','accidental','ambiguous','retained','retained_hit')}))
    require(len(rows)==32 and len(set(records.values()))==2,'missing regime or background')
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('dest',type=Path)
    a=p.parse_args()
    table(a.dest,review(a.folder))
