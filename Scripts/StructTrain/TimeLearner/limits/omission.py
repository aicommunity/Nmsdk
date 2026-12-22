"""Paired ordinary projects for first- and last-pulse omission on open development tasks."""
import argparse
import csv
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import sha, write, properties
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.stem_probe import pulses, ROOT


def examples(row):
    t = row['target']
    yield 'target',t
    yield 'without_first',t[1:]
    yield 'without_last',t[:-1]
    if t[1:3]==[273,430]:
        for tag,pair in [('distal',[405,445]),('early',[177,267])]:
            yield tag,[20,*pair,520]
            yield tag+'_prefix',[20,*pair]


def inspect(folder,ticks,model,method):
    graph = check_graph(folder,model,method)
    path = folder/'Signals/trace.csv'
    with path.open() as f:
        reader = csv.reader(f)
        ids = [t.split(' [')[-1].rstrip(']') for t in next(reader)]
        data = dict(zip(ids,zip(*[list(map(float,x)) for x in reader])))
    require(len(data)==len(ids) and all(len(y)==1600 and all(map(math.isfinite,y)) for y in data.values())
            and all(abs(t-k/20000)<2e-12 for k,t in enumerate(data['model_time'])),'samples')
    require(pulses(data['Model.DatasetMatrix.Generator1.Output'])==[[i,20] for i in ticks],'source')
    output = data['Model.Neuron.Output']
    require(output==data['Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy'],'delivered')
    v = data['Model.Neuron.LTZone.OutputPotential']
    return dict(graph=graph,model=model['sha256'],ticks=ticks,events=[k for k,w in pulses(output)],
                peak=max(v),at=v.index(max(v)),threshold=model['threshold'],recording=sha(path))


def check(source,root,exe=None,loader=()):
    fit = verify(source)
    model = json.loads(properties(source/'project')['PacketModel'])
    template = ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+fit['method'])
    if exe:
        require(sha(exe)==fit['binary'],'wrong binary')
        root.mkdir()
        shutil.copy2(exe,root/'NeuroModelerConsole')
        shutil.copy2(exe.with_suffix('.ini'),root/'NeuroModelerConsole.ini')
    graphs = set()
    for name,ticks in examples(fit):
        folder = root/name
        if exe:
            assemble(source/'project/network',ticks,folder,template)
            graphs.add(check_graph(folder,model,fit['method']))
            with (folder/'console.log').open('xb') as log:
                subprocess.run([*loader,root/'NeuroModelerConsole','--config',folder/'Project.ini',
                                '--start-calc','--calc-time','0.08','--save-project','--exit-after-calc'],
                               cwd=folder,stdout=log,stderr=subprocess.STDOUT,timeout=240,check=True)
        result = inspect(folder,ticks,model,fit['method'])
        graphs.add(result['graph'])
        require(len(graphs)==1,'changed classifier')
        recorded = folder/'result.json'
        if exe:
            write(recorded,result)
        else:
            require(result==json.loads(recorded.read_bytes()),'changed omission result')
        yield dict(source=source.name,case=name,ticks=' '.join(map(str,ticks)),
                   events=' '.join(map(str,result['events'])),peak=result['peak'],threshold=result['threshold'])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--exe',type=Path)
    p.add_argument('--loader',nargs=2)
    a = p.parse_args()
    args = [a.loader[0],'--library-path',a.loader[1]] if a.loader else []
    for r in check(a.source,a.output.resolve(),a.exe,args):
        print(r['source'],r['case'],r['events'] or '-',flush=True)
