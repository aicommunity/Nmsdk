"""Verify a plain project and its downstream contact after save and process restart."""
import argparse
import csv
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require, digest
from TimeLearner.packet_project_reader import observation, read
from TimeLearner.packet_project_worker import sha, write
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.plain_project import assemble,links_from

ELECTRICAL = {'Threshold','ThresholdOff','Resistance','Capacity','FeedbackGain','SecretionTC',
              'DissociationTC','TypicalPulseDuration','UsePulseSignal','Weight','UseAveragePotential',
              'NumExcitatorySynapses','UseAverageLTZonePotential','NumSomaMembraneParts',
              'NumDendriteMembranePartsVec','RelayCount','PulseLength','PulseAmplitude'}


def signature(path,fields=ELECTRICAL):
    data = path.read_bytes()
    require(not any(s in data for s in (b'PacketMode',b'PacketTarget',b'IsNeedToTrain',b'TimeLearner')),
            'active training dependency')
    root = ET.fromstring(data).find('Model')
    params = {}
    def visit(part,prefix):
        for e in part.findall('Parameters/*'):
            if e.tag in fields:
                params[prefix+'.'+e.tag] = e.text
        for child in part.findall('Components/*'):
            visit(child,prefix+'.'+child.tag)
    visit(root,'Model')
    if root.find('Links') is None:
        return params,None
    connections = sorted(links_from(root.find('Links')))
    require(len(connections)==len(set(connections)),'duplicate connection')
    return params,connections


def check_topology(folder,request,values,links):
    from TimeLearner.limits.fork_probe import signature as wiring, node, wire
    fields=ELECTRICAL | {'UseElementDefaults','UseAverageDendritesPotential','StructureBuildMode',
                         'RestingResistance','FBResistance','Type','UseAverageSynapsis'}
    values,_=signature(folder/'Model_00.xml',fields)
    other,_=signature(folder/'Parameters_00.xml',fields)
    require(values==other and values['Model.Neuron.UseElementDefaults']=='0','topology defaults')
    split,tip = request['site'],request['tip']
    join = int(request['topology']=='fork')
    graph = wiring(folder)
    require(graph['mode']=='0' and graph['soma']=='1' and graph['average']=='1'
            and len(graph['order'])==tip+split-join+2,'explicit cable order')
    expected = []
    for channel,generator in [('ExcChannel','NegGenerator'),('InhChannel','PosGenerator')]:
        def part(depth,side=False):
            return node(depth,side)+'.'+channel
        expected.extend([wire('Neuron.'+generator,part(i)) for i in [tip,split]])
        for i in range(1,tip+1):
            expected.append(wire(part(i),part(i-1,i==split+1)))
        for i in range(split,join,-1):
            expected.append(wire(part(i,True),part(i-1,i-1>join)))
            for key in ['Capacity','Resistance','UseAveragePotential','RestingResistance',
                        'FBResistance','Type','UseAverageSynapsis']:
                if key=='Capacity' and i==split and 'receiver_scales' in request:
                    require(float(values['Model.'+part(i,True)+'.Capacity'])==25e-12,'side capacity')
                    continue
                require(values['Model.'+part(i,True)+'.'+key]==values['Model.'+part(i)+'.'+key],
                        'side cable parameters')
    actual=[e for e in links if e[2].startswith('Neuron.') and e[3]=='ChannelInputs']
    require(sorted(actual)==sorted(expected),'unexpected channel wiring')


def check_graph(folder,model,method):
    values,links = signature(folder/'Model_00.xml')
    other,_ = signature(folder/'Parameters_00.xml')
    require(values==other,'different saved settings')
    request = model['request']
    require(float(values['Model.Neuron.LTZone.Threshold'])==model['threshold'],'threshold drift')
    contacts = sorted((s,d) for s,o,d,i,*_ in links if i=='Input' and d.startswith('Neuron.'))
    require(('Neuron','Output','Follower.Dendrite1_1.ExcSynapse1','Input','-1','-1') in links,
            'no downstream contact')
    if method=='A':
        require(len(contacts)==4 and float(values['Model.Stem.Soma.FeedbackGain'])==request['gain']
                and float(values['Model.Stem.LTZone.Threshold'])==request['turn_on'],'active stem')
        for k,((source,target),count,r) in enumerate(zip(contacts,request['unit_links'],request['synapse_ohms']),1):
            require(source==f'Path{k}Delay2' and target==f'Neuron.Dendrite{k}_1.ExcSynapse1'
                    and int(values[f'Model.Path{k}Delay1.RelayCount'])==count
                    and int(values[f'Model.Path{k}Delay2.RelayCount'])==40
                    and float(values['Model.'+target+'.Resistance'])==r,'relay or resistance')
            if 'receiver_scales' in request:
                c=float(values[f'Model.Neuron.Dendrite{k}_1.ExcChannel.Capacity'])
                require(c==25e-12*request['receiver_scales'][k-1],'receiver capacity')
    else:
        length = request.get('tip',request['length'])
        if 'topology' in request:
            check_topology(folder,request,values,links)
        require(int(values['Model.Neuron.NumDendriteMembranePartsVec'])==length,'cable length')
        positions = [1,request['site'],request['length']]
        if 'tip' in request:
            positions.append(length)
        expected = [(i,1) for i in positions]
        if 'middle_contacts' not in request:
            expected.append((request['site'],2))
        if 'extra_contact' in request:
            x = request['extra_contact']
            require(abs(x-request['site'])<=1 and 1<x<request['length'] and
                    request['middle_contacts']==1 and request['resistance']==86e6,'extra contact')
            expected.append((x,2 if x==request['site'] else 1))
            for i,j in expected:
                part = f'Neuron.Dendrite1_{i}'
                require((f'{part}.ExcSynapse{j}','Output',f'{part}.ExcChannel','SynapticInputs','-1','-1')
                        in links,'contact not delivered')
        require(contacts==sorted(('DatasetMatrix.Generator1',f'Neuron.Dendrite1_{i}.ExcSynapse{j}')
                                  for i,j in expected),'contact locations')
        for i,j in expected:
            r = request['resistance'] if i==request['site'] else (
                request.get('shared_resistance',86e6) if i==length else 86e6)
            if 'contact_ohms' in request:
                r=request['contact_ohms'][positions.index(i)]
            if 'receiver_scales' in request:
                c=float(values[f'Model.Neuron.Dendrite1_{i}.ExcChannel.Capacity'])
                require(c==25e-12*request['receiver_scales'][positions.index(i)],'contact capacity')
            require(float(values[f'Model.Neuron.Dendrite1_{i}.ExcSynapse{j}.Resistance'])==r,'contact')
    return digest([values,links])


def trace(csv_file,row,n):
    with csv_file.open() as f:
        reader = csv.reader(f)
        titles = next(reader)
        channels = list(zip(*[list(map(float,x)) for x in reader]))
    require(len(channels)==len(titles) and len(channels[0])==n,'recording size')
    paths = [t.split(' [')[-1].rstrip(']') for t in titles]
    answers = []
    for path,expected in [('model_time',row.time),('Model.DatasetMatrix.Generator1.Output',row.source),
                          ('Model.Neuron.Output',row.output),('Model.Neuron.LTZone.OutputPotential',row.potential),
                          ('Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy',row.output)]:
        require(paths.count(path)==1,'missing or duplicate channel '+path)
        recorded = channels[paths.index(path)]
        mismatch = next((i for i,(a,b) in enumerate(zip(recorded,expected))
                        if not math.isfinite(a) or abs(a-b)>(1e-12 if path.endswith('Potential') else 0)),None)
        require(mismatch is None,f'first difference in {path} tick {mismatch}')
        if path=='Model.Neuron.Output':
            answers = [i for i,x in enumerate(recorded) if x and (not i or not recorded[i-1])]
    return answers


def run_trial(a):
    exe = a.executable.resolve()
    require(sha(exe)==a.expected_sha,'wrong executable')
    loader = [a.loader[0],'--library-path',a.loader[1]] if a.loader else []
    train = verify(a.training)
    require(train['success'],'unsuccessful source')
    job = read(a.reference/'job.json')
    rows,model,_,_ = observation(a.reference/'project',a.reference/'job.json')
    require(train['model']==model['sha256'] and train['method']==job['method'],'different reference')
    method = job['method']
    template = Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+method)
    root = a.destination.resolve()
    root.mkdir()
    runtime = root/'runtime'
    runtime.mkdir()
    binary = runtime/'NeuroModelerConsole'
    shutil.copy2(exe,binary)
    shutil.copy2(exe.with_suffix('.ini'),binary.with_suffix('.ini'))
    signatures = set()
    for i in a.indices:
        x = job['inputs']['windows'][i]
        folder = root/('case'+str(i))
        assemble(a.training/'project/network',x,folder,template)
        pre = check_graph(folder,model,method)
        signatures.add(pre)
        require(len(signatures)==1,'graph changed with stimulus')
        for attempt in range(2):
            require(not (folder/'Signals/trace.csv').exists(),'stale recording')
            snapshot = folder/('before'+str(attempt))
            snapshot.mkdir()
            for filename in ('Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml'):
                shutil.copyfile(folder/filename,snapshot/filename)
            start = time.monotonic()
            with (snapshot/'console.log').open('xb') as log:
                proc = subprocess.Popen([*loader,binary,'--config',folder/'Project.ini','--start-calc',
                        '--calc-time',str(a.samples/20000),'--save-project','--exit-after-calc'],
                        cwd=folder,stdout=log,stderr=subprocess.STDOUT)
                try:
                    code = proc.wait(480)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
            require(code==0 and b'Project saved' in (snapshot/'console.log').read_bytes(),'project execution')
            require(pre==check_graph(folder,model,method),'graph changed on disk')
            csv_file = snapshot/'trace.csv'
            (folder/'Signals/trace.csv').rename(csv_file)
            events = trace(csv_file,rows[i],a.samples)
            if attempt:
                require(sha(csv_file)==sha(folder/'before0/trace.csv'),'changed raw signals after reopening')
            result = dict(index=i,attempt=attempt,method=method,pid=proc.pid,wall=time.monotonic()-start,
                          binary=sha(binary),model=train['model'],graph=pre,ticks=x,events=events,
                          samples=a.samples,recording=sha(csv_file))
            write(snapshot/'result.json',result)
            print(root.name,i,attempt,events,pre[:10],round(result['wall'],2),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('expected_sha')
    parser.add_argument('training',type=Path)
    parser.add_argument('reference',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--indices',type=int,nargs='+',default=[0,1])
    parser.add_argument('--samples',type=int,choices=[1600,30001],default=30001)
    parser.add_argument('--loader',nargs=2)
    run_trial(parser.parse_args())
