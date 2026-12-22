"""Confirm extrema of one fixed grid using ordinary saved NeuroModeler projects."""
import argparse
import csv
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import sha, write, properties
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.stem_probe import pulses,ROOT


def confirm(folder,row,silent):
    with (folder/'Signals/trace.csv').open() as f:
        reader = csv.reader(f)
        ids = [t.split(' [')[-1].rstrip(']') for t in next(reader)]
        data = dict(zip(ids,zip(*[list(map(float,x)) for x in reader])))
    require(len(data)==len(ids) and all(len(line)==1600 and all(map(math.isfinite,line))
                                      for line in data.values()),'samples')
    require(all(abs(t-k/20000)<2e-12 for k,t in enumerate(data['model_time'])),'clock')
    require(pulses(data['Model.DatasetMatrix.Generator1.Output'])==[[i,20] for i in row['ticks']],'stimulus')
    output = data['Model.Neuron.Output']
    require(output==data['Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy'],'receiver')
    spikes = [k for k,w in pulses(output)]
    v = data['Model.Neuron.LTZone.OutputPotential']
    error = None
    if silent or not spikes:
        require(not spikes,'reset in measurement')
        error = max(abs(row[k]-max(q)) for k,q in [('early',v[:520]),('late',v[520:1021]),('tail',v[1021:])])
        require(error<=1e-10,'predicted extrema')
    if not silent:
        first = 'silent' if not spikes else 'early' if spikes[0]<520 else 'hit' if spikes[0]<=1020 else 'late'
        require(first==row['first'],'threshold decision')
        # A miss on a mandatory positive is a scientific outcome. The
        # extrema map predicts the first crossing only, not subsequent spikes.
        if row['label']=='accept' and first=='hit':
            require(len(spikes)==1,'repeated positive reply')
    return spikes,error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('grid',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--loader',nargs=2)
    parser.add_argument('--finish-missing',action='store_true',
                        help='Recover absent result files from existing, complete primary traces only')
    a = parser.parse_args()
    require(not (a.finish_missing and a.exe),'cannot combine recovery and simulation')
    fit = verify(a.source)
    s = json.loads((a.grid/'summary.json').read_bytes())
    require(fit['model']==s['model'] and fit['success'],'different fit')
    model = json.loads(properties(a.source/'project')['PacketModel'])
    template = ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+fit['method'])
    dest = a.output.resolve()
    exe = dest/'NeuroModelerConsole'
    if a.exe:
        require(sha(a.exe)==fit['binary'],'wrong binary')
        dest.mkdir()
        shutil.copy2(a.exe,exe)
        shutil.copy2(a.exe.with_suffix('.ini'),exe.with_suffix('.ini'))
    loader = [a.loader[0],'--library-path',a.loader[1]] if a.loader else []
    seen = set()
    for key in ['target','nearest_false','strongest_remote','nearest_rejection','random',
                'threshold_neighbour','weakest_positive','strongest_negative']:
        row = s['chosen'].get(key)
        if not row or tuple(row['ticks']) in seen:
            continue
        seen.add(tuple(row['ticks']))
        for silent in ([False,True] if row['first']!='silent' else [False]):
            name = key+('_measure' if silent else '')
            folder = dest/name
            expected = dict(model,threshold=.99) if silent else model
            if a.exe:
                assemble(a.source/'project/network',row['ticks'],folder,template)
                if silent:
                    for xml in ['Model_00.xml','Parameters_00.xml']:
                        tree = ET.parse(folder/xml)
                        tree.find('Model/Components/Neuron/Components/LTZone/Parameters/Threshold').text = format(.99,'.17g')
                        tree.write(folder/xml,encoding='utf-8')
                graph = check_graph(folder,expected,fit['method'])
                with (folder/'console.log').open('xb') as log:
                    subprocess.run([*loader,exe,'--config',folder/'Project.ini','--start-calc','--calc-time','0.08',
                                    '--save-project','--exit-after-calc'],cwd=folder,stdout=log,stderr=subprocess.STDOUT,
                                   timeout=240,check=True)
                require(graph==check_graph(folder,expected,fit['method']),'graph changed')
            graph = check_graph(folder,expected,fit['method'])
            spikes,error = confirm(folder,row,silent)
            result = dict(name=name,model=fit['model'],graph=graph,events=spikes,error=error,
                          binary=fit['binary'],input=row,recording=sha(folder/'Signals/trace.csv'))
            if a.finish_missing and not (folder/'result.json').exists():
                require(b'Project saved' in (folder/'console.log').read_bytes(),'incomplete recording')
                write(folder/'result.json',result)
            elif a.exe:
                write(folder/'result.json',result)
            else:
                require(result==json.loads((folder/'result.json').read_bytes()),'changed result')
            print(dest.name,name,row['ticks'][1:3],spikes,error,flush=True)


if __name__=='__main__':
    main()
