"""An explicitly unadmitted operating point for testing loss of isolated selectivity."""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.transfer_trial import inputs,setup,run,read_trace,report
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.stream_trial import stream,evaluate,require,sha,write


def measure(args):
    fit,model,root,command,template=setup(args)
    initial=model['threshold']
    teach=model['passes'][0]['fragments'][:2]
    require(model['adjust']=='threshold' and [r['accept'] for r in teach]==[True,False] and
            all(r['source'][0]==300 and not r['calibration'] for r in teach),'teaching pair')
    lo=max(teach[0]['early'],*(teach[1][k] for k in ('early','late','tail')))
    hi=teach[0]['late']
    require(lo<hi<model['bounds']['low'],'no conflict with isolated inputs')
    threshold=(lo+hi)*.5
    def trial(tag,seq,n,value):
        folder=root/tag
        altered=dict(model,threshold=value)
        if command:
            assemble(args.source/'project/network',seq,folder,template,
                     **({'stream_samples':n} if n>1600 else {}))
            check_graph(folder,model,fit['method'])
            for file in ('Model_00.xml','Parameters_00.xml'):
                tree=ET.parse(folder/file)
                tree.find('Model/Components/Neuron/Components/LTZone/Parameters/Threshold').text=format(value,'.17g')
                tree.write(folder/file,encoding='utf-8')
            before=check_graph(folder,altered,fit['method'])
            run(command,folder,n/20000,12000 if n>1600 else 240)
            require(check_graph(folder,altered,fit['method'])==before,'mutated graph')
        graph=check_graph(folder,altered,fit['method'])
        r,_=read_trace(folder,seq,n)
        return dict(case=tag,threshold=value,within=lo<value<=hi,
                    admitted=model['bounds']['low']<value<=model['bounds']['high'],
                    spikes=' '.join(map(str,r['events'])),model=fit['model'],graph=graph,
                    binary=args.binary_sha,recording=r['recording']),r['events']
    cases=[('positive',fit['weak']),('foil',fit['limiter']),
           ('context',teach[0]['source']),('negative',teach[1]['source'])]
    out=[]
    for tag,x in cases:
        for key,value in [('standard',initial),('relaxed',threshold)]:
            row,events=trial(key+'-'+tag,x,1600,value)
            require(bool(events)==(tag=='positive' or key=='relaxed' and tag in ('foil','context')),
                    'unconfirmed first crossing')
            out.append(dict(**row,policy='',actual='',miss='',extra='',design=''))
    plan=stream(fit['target'],'mixed',20,args.seed)
    def keep(file,x):
        if command:
            write(file,x)
        require(json.loads(file.read_bytes())==json.loads(json.dumps(x)),'changed record')
    keep(root/'mixed.json',plan)
    row,events=trial('mixed',plan['kept'],plan['n'],threshold)
    for embedded in [False,True]:
        details,m=evaluate(fit,plan,embedded,events)
        keep(root/'mixed'/(m['policy']+'.json'),dict(events=events,**details))
        out.append(dict(**row,**{k:m[k] for k in ['policy','actual','miss','extra']},
                        design=sha(root/'mixed.json')))
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    inputs(parser)
    parser.add_argument('--seed',type=int,required=True)
    args=parser.parse_args()
    report(args,measure(args))
