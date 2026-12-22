"""Count physical driven synapses on two historical frozen dendritic receivers."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import run,sha,write,properties
from TimeLearner.packet_project_reader import observation,read
from TimeLearner.limits.transfer_trial import run as physical,read_trace,report,runtime
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import signature
from TimeLearner.limits.stem_probe import ROOT

ASSIGNED = {'split':([20,273,430,520],[[20,405,445,520],[20,177,267,520]],{1:4,23:4,61:1,62:3}),
            'displaced':([20,93,389,520],[[20,365,405,520],[20,366,406,520]],{1:4,32:1,33:3,106:2,107:2})}


def check(folder,expected):
    values,links = signature(folder/'Model_00.xml')
    contacts = [dst for src,out,dst,inp,*_ in links if dst.startswith('Neuron.') and inp=='Input']
    require(len(contacts)==len(set(contacts))==12,'driven contacts')
    counts = Counter()
    for c in contacts:
        m = re.fullmatch(r'Neuron\.Dendrite1_(\d+)\.ExcSynapse(\d+)',c)
        require(m and float(values['Model.'+c+'.Resistance'])==344e6,'unexpected bank')
        counts[int(m.group(1))]+=1
        require([src for src,out,dst,inp,*_ in links if dst==c and inp=='Input']==['DatasetMatrix.Generator1'],
                'extra or missing driver')
    require(dict(counts)==expected,'wrong section')
    return values,links


def experiment(a):
    target,foils,counts = ASSIGNED[a.case]
    root = a.output.resolve()
    template = ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-D'
    if a.exe:
        root.mkdir()
        shutil.copyfile(a.source,root/'original.json')
    cmd = runtime(a.exe,a.binary_sha,root/'runtime',None)
    job = dict(read(root/'original.json'),node=17,binary=a.binary_sha,limit=900,
               export=True,inputs=[target,*foils],start=0)
    require(job['target']==target and not job['train'],'job')
    if cmd:
        write(root/'job.json',job)
        run(root/'project',template,root/'job.json',cmd[0],[],17)
    require(read(root/'job.json')==job,'source changed')
    after = properties(root/'project')
    require(not after.get('PacketExportError'),str(after.get('PacketExportError')))
    rows,model,_,_ = observation(root/'project',root/'job.json')
    for i,(ref,ticks) in enumerate(zip(rows,job['inputs'])):
        folder = root/str(i)
        if cmd:
            assemble(root/'project/network',ticks,folder,template)
            before = check(folder,counts)
            physical(cmd,folder)
            require(before==check(folder,counts),'changed graph')
        check(folder,counts)
        res,volts = read_trace(folder,ticks)
        error = max(abs(x-y) for x,y in zip(volts,ref.potential))
        events = [j for j,x in enumerate(ref.output[:1600]) if x and (not j or not ref.output[j-1])]
        require(res['events']==events and error<1e-12,'different response')
        yield dict(case=a.case,family=model['baseline'],selected=model.get('selected_baseline',model['baseline']),
                   sections=' '.join(str(k)+'x'+str(v) for k,v in counts.items()),contacts=sum(counts.values()),
                   ohms=344000000,ticks=' '.join(map(str,ticks)),events=' '.join(map(str,events)),error=error,
                   source=sha(root/'original.json'),model=model['sha256'],recording=res['recording'])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('case',choices=ASSIGNED)
    p.add_argument('output',type=Path)
    p.add_argument('binary_sha')
    p.add_argument('--exe',type=Path)
    p.add_argument('--source',type=Path)
    args = p.parse_args()
    report(args,experiment(args))
