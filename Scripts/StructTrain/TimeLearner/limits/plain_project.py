"""Materialize the verified active circuit in ordinary NeuroModeler project files."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import shutil
import xml.etree.ElementTree as ET
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.limits.protocol import validate_times
from TimeLearner.packet_project_worker import sha, write

# The archived profiles instantiate these concrete types under private names.
# Copy the actual public parameters of every instance, including all children.
TYPES = {'A1PassiveNode':'NPLTZone'}
for _topology in ('independent','branch'):
    for _suffix,_public in {
        'Neuron':'NSPNeuronGen','LTZone':'NPulseLTZoneThreshold',
        'PositiveGenerator':'NPNeuronPosCGenerator','NegativeGenerator':'NPNeuronNegCGenerator',
        'Body_Membrane':'NPMembraneBio','Body_ExcChannel':'NPExcChannelBio',
        'Body_InhChannel':'NPInhChannelBio','Body_ExcSynapse':'NPSynapseBio',
        'Body_InhSynapse':'NPSynapseBio'}.items():
        TYPES['AxoneReceiverKernel_'+_topology+'_c25pf_'+_suffix] = _public


def prop(node,key,value,kind):
    x = node.find(key)
    if x is None:
        x = ET.SubElement(node,key,Type=kind,PType='257',IoType='17')
    x.text = str(value)
    return x


def links_from(xml):
    for group in xml:
        item, *connectors = group
        require(item.tag=='Item' and connectors,'link group')
        for dest in connectors:
            require(dest.tag=='Connector','link destination')
            yield item.text,item.get('Name'),dest.text,dest.get('Name'),item.get('Index'),dest.get('Index')


def links_to(node,edges):
    groups = {}
    node.clear()
    node.set('Type','ULinksList')
    for src,out,dst,inp,so,di in edges:
        key = src,out,so
        if key not in groups:
            group = groups[key] = ET.SubElement(node,'elem',Type='ULink')
            ET.SubElement(group,'Item',Type='ULinkSide',Index=so,Name=out).text = src
        ET.SubElement(groups[key],'Connector',Type='ULinkSide',Index=di,Name=inp).text = dst
    node.set('Size',str(len(groups)))


def part(node,path):
    return node.find('/Components/'.join(path.split('.')))


def assemble(network,ticks,destination,template,*,stream_samples=None):
    ticks = validate_times(ticks,21)
    if stream_samples is None:
        require(len(ticks)<=256 and ticks[-1]<=29980,'input bounds')
    else:
        require(type(stream_samples) is int and 0<stream_samples<=2000000
                and ticks[-1]+20<stream_samples,'stream bounds')
    state = json.loads((network/'connections.json').read_bytes())
    require(state['frequency']==20000 and state['receiver']=='Neuron' and
            state['source']=='DatasetMatrix.Generator1','graph roots')
    doc = ET.parse(network/'Model_00.xml')
    model = doc.getroot().find('Model')
    nodes = model.find('Components')
    raw_links = list(links_from(model.find('Links')))
    src = state['source']
    receiver = state['receiver']
    neuron = nodes.find(receiver)
    require(float(neuron.findtext('Components/LTZone/Parameters/Threshold'))==state['threshold'],
            'export threshold')
    params = nodes.find('DatasetMatrix/Parameters')
    params.find('MaxSpikesPerFeature').text = str(len(ticks))
    matrix = params.find('MatrixData')
    matrix.set('Rows',str(len(ticks)))
    matrix.text = ' '.join(format((b-a)/20000,'.17g') for a,b in zip((0,)+ticks,ticks))
    params.find('Delay').text = '2' if stream_samples is None else str(1+stream_samples//20000)
    edges = [e for e in raw_links if e[0].startswith('Neuron.') and e[2].startswith('Neuron.')]
    def wire(source,target,output='Output',input_='Input'):
        edges.append((source,output,target,input_,'-1','-1'))
    def check_link(source,target):
        actual = [(s,o) for s,o,d,i,*_ in raw_links if d==target and i=='Input']
        require(actual==[(source,'Output')],'exported wiring '+target)
    if 'paths' in state:
        # Keep the active common segment and the two real relay chains per
        # path. The default tree would reconnect bypassed active segments on build.
        stem = state['stem']
        check_link(src,'Axon')
        require(stem=='Axon.Stem.Segment1' and len(state['paths'])==4,'stem')
        common = part(nodes,stem)
        common.tag='Stem'
        nodes.remove(nodes.find('Axon'))
        nodes.remove(neuron)
        nodes.append(common)
        wire(src,'Stem')
        for s,o,d,i,so,di in raw_links:
            if s.startswith(stem+'.') and d.startswith(stem+'.'):
                edges.append((s.replace(stem,'Stem',1),o,d.replace(stem,'Stem',1),i,so,di))
        for k,path in enumerate(state['paths'],1):
            old,previous = stem,'Stem'
            require(len(path['delays'])==2,'delay pair')
            for j,item in enumerate(path['delays'],1):
                check_link(old,item['path'])
                count = item['links']
                require(1<=count<=1024,'relay count')
                name = f'Path{k}Delay{j}'
                delay = ET.SubElement(nodes,name,Class='NAxoneRelayChain')
                p = ET.SubElement(delay,'Parameters')
                prop(p,'RelayCount',count,'i')
                wire(previous,name)
                previous,old = name,item['path']
            check_link(old,path['contact'])
            wire(previous,path['contact'])
        nodes.append(neuron)
    else:
        contacts = [e for e in raw_links if e[0]==src and e[2].startswith('Neuron.')]
        require(contacts,'missing driven contacts')
        edges.extend(contacts)

    # A second ordinary neuron verifies delivery. Record the copy of the
    # actual synaptic input, irrespective of the second neuron's own threshold.
    follower = deepcopy(neuron)
    follower.tag = 'Follower'
    nodes.append(follower)
    for s,o,d,i,so,di in list(edges):
        if s.startswith('Neuron.') and d.startswith('Neuron.'):
            edges.append(('Follower'+s[6:],o,'Follower'+d[6:],i,so,di))
    port = 'Follower.Dendrite1_1.ExcSynapse1'
    wire(receiver,port)
    # Rdk groups outgoing links in component traversal order on reload.
    signals = [(src,'Output','source')]
    if 'paths' in state:
        signals.extend([('Stem','Output','stem')]+[(f'Path{k}Delay2','Output',f'path{k}') for k in range(1,5)])
    signals.extend([(receiver,'Output','response'),('Neuron.LTZone','OutputPotential','potential'),
                    (port,'OutInCopy','delivered')])
    meter = ET.SubElement(nodes,'Recorder',Class='NClassifierDynamicsRecorder')
    config = ET.SubElement(meter,'Parameters')
    for key,value,kind in [('SignalNamesCsv',','.join(s[2] for s in signals),'std::string'),
                           ('SavePath','Signals','std::string'),('FileName','trace.csv','std::string'),
                           ('SampleInterval',0,'d'),('FlushInterval',.01,'d'),
                           ('AppendMode',0,'b'),('Enable',1,'b')]:
        prop(config,key,value,kind)
    for source,out,_ in signals:
        wire(source,'Recorder',out,'Signals')
    links_to(model.find('Links'),edges)
    for n in nodes.iter():
        if n.get('Class') in TYPES:
            n.set('Class',TYPES[n.get('Class')])
        if n.text in TYPES:
            n.text = TYPES[n.text]
    payload = ET.tostring(doc.getroot(),encoding='utf-8')
    require(all(word not in payload for word in (b'PacketMode',b'PacketTarget',b'TimeLearner',
                b'AxoneReceiverKernel_',b'A1PassiveNode')),'training dependency')
    destination.mkdir()
    (destination/'Model_00.xml').write_bytes(payload)
    props = deepcopy(doc.getroot())
    props.tag='SaveProperties'
    inner = props.find('Model')
    inner.remove(inner.find('Links'))
    (destination/'Parameters_00.xml').write_bytes(ET.tostring(props,encoding='utf-8'))
    shutil.copyfile(template/'Interface.xml',destination/'Interface.xml')
    config = (template/'Project.ini').read_text().replace(template.name,destination.name)
    (destination/'Project.ini').write_text(config)
    write(destination/'origin.json',dict(network=sha(network/'Model_00.xml'),manifest=sha(network/'connections.json'),
          ticks=ticks,links=len(edges),model=sha(destination/'Model_00.xml'),parameters=sha(destination/'Parameters_00.xml')))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('network',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('ticks',type=int,nargs='+')
    options = parser.parse_args()
    assemble(options.network,options.ticks,options.destination,
             Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-A')
