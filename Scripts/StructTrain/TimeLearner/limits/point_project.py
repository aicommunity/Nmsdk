"""Ordinary-project controls with direct delays and two receiver geometries."""
import argparse
from copy import deepcopy
import csv
import math
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import sha
from TimeLearner.limits.stem_probe import pulses,ROOT
from TimeLearner.limits.plain_project import assemble,links_from,links_to,prop
from TimeLearner.limits.plain_trial import signature


def configure(folder,goal,threshold,point,parameter):
    for filename in ['Model_00.xml','Parameters_00.xml']:
        tree = ET.parse(folder/filename)
        model = tree.find('Model')
        nodes = model.find('Components')
        nodes.remove(nodes.find('Stem'))
        receiver = nodes.find('Neuron')
        receiver.find('Components/LTZone/Parameters/Threshold').text = format(threshold,'.17g')
        nodes.find('Recorder/Parameters/SignalNamesCsv').text = 'source,path1,path2,path3,path4,response,potential,delivered'
        if point:
            # One soma with four physical contacts. An unused dendrite has no source.
            receiver.find('Parameters/NumSomaMembraneParts').text = '1'
            lengths = receiver.find('Parameters/NumDendriteMembranePartsVec')
            lengths.set('Size','1')
            lengths.text='1'
            parts = receiver.find('Components')
            for k in range(2,5):
                parts.remove(parts.find(f'Soma{k}'))
                parts.remove(parts.find(f'Dendrite{k}_1'))
            soma = parts.find('Soma1')
            soma.find('Parameters/NumExcitatorySynapses').text = '4'
            synapses = soma.find('Components')
            for k in range(1,5):
                s=deepcopy(parts.find('Dendrite1_1/Components/ExcSynapse1'))
                s.tag = f'ExcSynapse{k}'
                if k==1:
                    synapses.remove(synapses.find(s.tag))
                synapses.insert(k-1,s)
        for k,start in enumerate(goal,1):
            for j,count in enumerate([40+520-start,40],1):
                delay = nodes.find(f'Path{k}Delay{j}')
                parameters = delay.find('Parameters')
                if not parameter:
                    parameters.find('RelayCount').text=str(count)
                else:
                    delay.set('Class','NAxoneDelay')
                    parameters.remove(parameters.find('RelayCount'))
                    duration=count/20000
                    if int(duration*20000)<count:
                        duration=math.nextafter(duration,math.inf)
                    require(int(duration*20000)==count,'delay rounding')
                    prop(parameters,'DelayTime',format(duration,'.17g'),'d')
        links=model.find('Links')
        if links is not None:
            edges=[]
            for src,out,dst,inp,so,di in links_from(links):
                if dst=='Stem' or dst.startswith('Stem.') or src.startswith('Stem.'):
                    continue
                if src=='Stem':
                    if dst=='Recorder':
                        continue
                    src='DatasetMatrix.Generator1'
                if point:
                    if src.startswith('Path') and dst.startswith('Neuron.'):
                        dst='Neuron.Soma1.ExcSynapse'+src[4]
                    if any(s.startswith(f'Neuron.Soma{k}') or s.startswith(f'Neuron.Dendrite{k}_')
                           for s in (src,dst) for k in range(2,5)):
                        continue
                edges.append((src,out,dst,inp,so,di))
            if point:
                for k in range(2,5):
                    edges.append((f'Neuron.Soma1.ExcSynapse{k}','Output','Neuron.Soma1.ExcChannel',
                                  'SynapticInputs','-1','-1'))
            links_to(links,edges)
        tree.write(folder/filename,encoding='utf-8')


def signals(folder,goal,ticks):
    with (folder/'Signals/trace.csv').open() as f:
        reader = csv.reader(f)
        ids = [t.split(' [')[-1].rstrip(']') for t in next(reader)]
        data = dict(zip(ids,zip(*[list(map(float,x)) for x in reader])))
    require(len(data)==9 and all(len(y)==1600 and all(map(math.isfinite,y)) for y in data.values())
            and all(abs(t-k/20000)<2e-12 for k,t in enumerate(data['model_time'])),'samples')
    require(pulses(data['Model.DatasetMatrix.Generator1.Output'])==[[i,20] for i in ticks],'source')
    for k,start in enumerate(goal,1):
        require(pulses(data[f'Model.Path{k}Delay2.Output'])==[[i+600-start,20] for i in ticks],'path timing')
    y=data['Model.Neuron.Output']
    require(y==data['Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy'],'delivery')
    v=data['Model.Neuron.LTZone.OutputPotential']
    return dict(events=[k for k,w in pulses(y)],early=max(v[:520]),late=max(v[520:1021]),tail=max(v[1021:]),
                recording=sha(folder/'Signals/trace.csv'))


def simulate(folder,network,goal,ticks,threshold,point,parameter,exe,loader):
    assemble(network,ticks,folder,ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-A')
    configure(folder,goal,threshold,point,parameter)
    pre=signature(folder/'Model_00.xml')
    with (folder/'console.log').open('xb') as log:
        subprocess.run([*loader,exe,'--config',folder/'Project.ini','--start-calc','--calc-time','0.08',
                        '--save-project','--exit-after-calc'],cwd=folder,stdout=log,stderr=subprocess.STDOUT,
                        timeout=180,check=True)
    require(pre==signature(folder/'Model_00.xml'),'changed graph')
    return signals(folder,goal,ticks)


def binary(folder,exe):
    folder.mkdir()
    compiled=folder/'NeuroModelerConsole'
    shutil.copy2(exe,compiled)
    shutil.copy2(exe.with_suffix('.ini'),compiled.with_suffix('.ini'))
    return compiled


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe',type=Path)
    p.add_argument('network',type=Path)
    p.add_argument('folder',type=Path)
    a=p.parse_args()
    base=a.folder.resolve()
    exe=binary(base,a.exe)
    goal=[20,117,173,520]
    for name in ['direct','point','delay']:
        r=simulate(base/name,a.network,goal,goal,.99,name=='point',name=='delay',exe,[])
        print(name,r,flush=True)
