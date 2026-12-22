"""Paired physical measurements on an ordinary circuit. No fit or model admission."""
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
from TimeLearner.limits.plain_project import assemble,links_from,links_to
from TimeLearner.limits.plain_trial import signature

CASES = [(117,173),(117,174),(118,178),(118,179),(119,177)]
ROOT = Path(__file__).resolve().parents[4]


def pulses(values):
    require(set(values)<={0.,1.},'non-binary')
    starts = [i for i,y in enumerate(values) if y and (not i or not values[i-1])]
    ends = [i for i,y in enumerate(values) if not y and i and values[i-1]]
    require(len(starts)==len(ends),'cut pulse')
    return [[a,b-a] for a,b in zip(starts,ends)]


def instrument(folder, spec):
    for filename in ['Model_00.xml','Parameters_00.xml']:
        tree = ET.parse(folder/filename)
        model = tree.find('Model')
        nodes = model.find('Components')
        def set_value(path,value):
            nodes.find(path).text = format(value,'.17g') if isinstance(value,float) else str(value)
        set_value('Stem/Components/Soma/Parameters/FeedbackGain',spec['gain'])
        set_value('Stem/Components/LTZone/Parameters/Threshold',spec['turn_on'])
        set_value('Neuron/Components/LTZone/Parameters/Threshold',spec['threshold'])
        links = model.find('Links')
        edges = [] if links is None else list(links_from(links))
        for k,count in enumerate(spec['unit_links'],1):
            set_value(f'Path{k}Delay1/Parameters/RelayCount',count)
            contact = f'Neuron.Dendrite{k}_1.ExcSynapse1'
            syn = nodes.find('/Components/'.join(contact.split('.'))+'/Parameters')
            require(syn.findtext('UsePulseSignal')=='1' and float(syn.findtext('Resistance'))==86e6,
                    'fixed pulse contact')
            edges.append((contact,'Output','Recorder','Signals','-1','-1'))
        if links is not None:
            links_to(links,edges)
        # Match the recording order and still identify columns by their full physical names.
        names = 'g1,g2,g3,g4,source,stem,path1,path2,path3,path4,response,potential,delivered'
        set_value('Recorder/Parameters/SignalNamesCsv',names)
        tree.write(folder/filename,encoding='utf-8')


def read_signals(folder, ticks, spec):
    with (folder/'Signals/trace.csv').open() as f:
        reader = csv.reader(f)
        ids = [t.split(' [')[-1].rstrip(']') for t in next(reader)]
        data = dict(zip(ids,zip(*[list(map(float,row)) for row in reader])))
    require(len(data)==14 and len(data['model_time'])==1600 and
            all(math.isfinite(x) for y in data.values() for x in y),'recording')
    require(pulses(data['Model.DatasetMatrix.Generator1.Output'])==[[i,20] for i in ticks],'input')
    stem = pulses(data['Model.Stem.Output'])
    paths,contacts = [],[]
    for k,count in enumerate(spec['unit_links'],1):
        path = pulses(data[f'Model.Path{k}Delay2.Output'])
        require(path==[[i+count+40,w] for i,w in stem],'relay waveform')
        paths.append(path)
        contacts.append(data[f'Model.Neuron.Dendrite{k}_1.ExcSynapse1.Output'])
    require(data['Model.Neuron.Output']==data['Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy'],
            'downstream input')
    potential = data['Model.Neuron.LTZone.OutputPotential']
    return dict(ticks=ticks,stem=stem,paths=paths,events=pulses(data['Model.Neuron.Output']),
                peak=max(potential),at=potential.index(max(potential))),contacts,potential


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path)
    parser.add_argument('template_fit',type=Path)
    parser.add_argument('failed_fit',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--loader',nargs=2)
    parser.add_argument('--ablate',action='store_true',help='restore one stem parameter at a time')
    a = parser.parse_args()
    ref,failed = verify(a.template_fit),verify(a.failed_fit)
    require(failed['target']==[20,117,173,520] and not failed['success'] and ref['success'] and
            ref['binary']==failed['binary']==sha(a.exe) and ref['method']==failed['method']=='A','input')
    base = json.loads(properties(a.failed_fit/'project')['PacketEvidence'])['request']
    fixture = json.loads((ROOT/'Tests/Integration/Libraries/data/C35.json').read_bytes())['A']
    m = json.loads(fixture['model'])
    full = m['request']
    require(base['unit_links']==full['delays'] and base['synapse_ohms']==[86e6]*4,'path control')
    loader = [a.loader[0],'--library-path',a.loader[1]] if a.loader else []
    root = a.destination.resolve()
    root.mkdir()
    exe = root/'NeuroModelerConsole'
    shutil.copy2(a.exe,exe)
    shutil.copy2(a.exe.with_suffix('.ini'),exe.with_suffix('.ini'))
    variants = [('fixed',base),('extended',dict(base,gain=full['gain'],turn_on=full['turn_on'],
                                                  threshold=m['threshold']))]
    if a.ablate:
        variants = [('gain',dict(base,gain=full['gain'])),('turn',dict(base,turn_on=full['turn_on']))]
    for mode,spec in variants:
        # A failed proposal stays silent at the measurement threshold. Only the archived fit has a working threshold.
        write(root/(mode+'.json'),spec)
        for i,pair in enumerate(CASES):
            ticks = [20,*pair,520]
            d = root/(mode+str(i))
            assemble(a.template_fit/'project/network',ticks,d,
                     ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-A')
            instrument(d,spec)
            expected = signature(d/'Model_00.xml')
            with (d/'console.log').open('xb') as log:
                subprocess.run([*loader,exe,'--config',d/'Project.ini','--start-calc','--calc-time','0.08',
                                '--save-project','--exit-after-calc'],cwd=d,stdout=log,stderr=subprocess.STDOUT,
                               timeout=180,check=True)
            require(expected==signature(d/'Model_00.xml'),'graph changed')
            result,contacts,v = read_signals(d,ticks,spec)
            if not i:
                original,original_contacts,original_v = result,contacts,v
            result.update(binary=sha(exe),recording=sha(d/'Signals/trace.csv'),
                          equal_stem=result['stem']==original['stem'],equal_contacts=contacts==original_contacts,
                          equal_v=v==original_v)
            write(d/'result.json',result)
            print(mode,pair,result['stem'],result['equal_contacts'],result['equal_v'],result['events'],flush=True)


if __name__=='__main__':
    main()
