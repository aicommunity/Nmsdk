"""Ordinary-project control for a bifurcation with fixed distances and synapses.

Separate the input beyond a chosen contact from that contact. Duplicate only
passive cable up to the join. Keep the receiver soma and the full source train.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import read, write, require
from TimeLearner.limits.plain_project import assemble, links_from, links_to
from TimeLearner.limits.transfer_trial import setup, inputs, run, read_trace


def path(i, side=False):
    if i == 0:
        return 'Soma1'
    return ('Dendrite2_' if side else 'Dendrite1_') + str(i)


def node(i, side=False):
    return 'Neuron.'+path(i,side)


def wire(first, second, port='ChannelInputs'):
    return first,'Output',second,port,'-1','-1'


def patch(folder, split, join, mode, threshold):
    for filename in ['Model_00.xml','Parameters_00.xml']:
        tree = ET.parse(folder/filename)
        model = tree.getroot().find('Model')
        neuron = model.find('Components/Neuron')
        parts = neuron.find('Components')
        neuron.find('Components/LTZone/Parameters/Threshold').text = format(threshold,'.17g')
        if mode!='auto':
            neuron.find('Parameters/StructureBuildMode').text = '0'
        if mode=='fork':
            require(0<=join<split and parts.find(path(split+1)) is not None, 'split bounds')
            index = list(parts).index(parts.find(path(split)))
            for i in range(split,join,-1):
                section = deepcopy(parts.find(path(i)))
                section.tag = path(i,True)
                require(parts.find(section.tag) is None,'unavailable side address')
                parts.insert(index,section)
                index += 1
            if filename=='Model_00.xml':
                links = model.find('Links')
                edges = list(links_from(links))
                for kind,gen in [('ExcChannel','NegGenerator'),('InhChannel','PosGenerator')]:
                    suffix = '.'+kind
                    old = wire(node(split+1)+suffix,node(split)+suffix)
                    require(edges.count(old)==1,'missing parent')
                    edges.remove(old)
                    edges.append(wire(node(split+1)+suffix,node(split,True)+suffix))
                    edges.append(wire('Neuron.'+gen,node(split)+suffix))
                    for i in range(split,join,-1):
                        edges.append(wire(node(i,True)+suffix,node(i-1,i-1>join)+suffix))
                # Copy local synapse-channel wiring, but no generator contacts.
                for i in range(split,join,-1):
                    prefix = node(i)+'.'
                    new = node(i,True)+'.'
                    internal = [e for e in edges if e[0].startswith(prefix) and e[2].startswith(prefix)]
                    require(internal,'missing intra-section wiring')
                    for a,b,c,d,e,f in internal:
                        edges.append((new+a[len(prefix):],b,new+c[len(prefix):],d,e,f))
                require(len(set(edges))==len(edges),'duplicate link')
                links_to(links,edges)
        tree.write(folder/filename,encoding='utf-8')


def signature(folder):
    root = ET.parse(folder/'Model_00.xml').getroot().find('Model')
    neuron = root.find('Components/Neuron')
    components = neuron.find('Components')
    order = [x.tag for x in components if x.tag.startswith(('Dendrite','Soma','LTZone'))]
    links = sorted(e for e in links_from(root.find('Links')) if e[2].startswith('Neuron.'))
    require(len(links)==len(set(links)) and len(order)==len(set(order)), 'duplicate components')
    require(order.index('Soma1')<order.index('LTZone') and
            all(wire('Neuron.Soma1.'+c,'Neuron.LTZone','Inputs') in links
                for c in ('ExcChannel','InhChannel')) and
            wire('Neuron.LTZone','Neuron.Soma1','InputFeedbackSignal') in links,'output connections')
    for a,b,c,d,e,f in links:
        if d=='ChannelInputs' and a.startswith('Neuron.Dendrite'):
            require(order.index(a.split('.')[1])<order.index(c.split('.')[1]),'propagation order')
    return dict(order=order, links=links, mode=neuron.findtext('Parameters/StructureBuildMode'),
                soma=neuron.findtext('Parameters/NumSomaMembraneParts'),
                average=neuron.findtext('Parameters/UseAverageDendritesPotential'),
                threshold=float(components.findtext('LTZone/Parameters/Threshold')))


def curve(ticks,req,split,join,fork,enabled=None):
    # Independent reference, valid for the nominal chain with one synapse per address.
    require(req['middle_contacts']==1 and req['middle_scale']==req['distal_scale']==1
            and req['resistance']==86e6,'nominal contact control')
    z = []
    x = 0.
    for k in range(1600):
        x += (float(any(t<=k<t+20 for t in ticks))-x)/20.
        z.append(x)
    contacts = {1,req['site'],req['length'],req['tip']}
    if enabled is not None:
        require(set(enabled)<=contacts,'unknown contact')
        contacts=set(enabled)
    def section(v, driven):
        x = 0.
        for k,a in enumerate(v):
            load = z[k]*1e7/86e6 if driven else 0.
            h = 1+load
            x += .2*h*(a+load-h*x)
            v[k] = x
    v = [0.]*1600
    side = None
    for i in range(req['tip'],-1,-1):
        if fork and i==split:
            side,v=v,[0.]*1600
        if fork and i==join:
            v=[(a+b)/2 for a,b in zip(v,side)]
            side=None
        if side is not None:
            section(side,False)
        section(v,i in contacts)
    return v


def measure(args):
    fit,model,root,command,template=setup(args)
    req=model['request']
    require(fit['method']=='D' and req.get('tip'),'single chain required')
    split=req[args.split]
    grid=read(args.grid)[fit['name']]
    require(grid['model']==fit['model'],'unmatched source map')
    chosen=grid['chosen']
    samples=[(key,chosen[key]['ticks']) for key in ('target','weakest_positive','strongest_negative')]
    samples.append(('single',[20]))
    def one(case):
        mode,(key,ticks)=case
        folder=root/(mode+'-'+key)
        if command:
            assemble(args.source/'project/network',ticks,folder,template)
            patch(folder,split,args.join,mode,.99)
            before=signature(folder)
            run(command,folder)
            after=signature(folder)
            require(before==after,'model differs after opening '+folder.name)
        graph=signature(folder)
        require(graph['mode']==('2' if mode=='auto' else '0') and graph['average']=='1'
                and graph['soma']=='1' and graph['threshold']==.99,'neuron settings')
        result,v=read_trace(folder,ticks)
        expected=curve(ticks,req,split,args.join,mode=='fork')
        error=max(abs(a-b) for a,b in zip(v,expected))
        require(not result['events'] and error<1e-10,'response mismatch '+folder.name+' '+str(error))
        row=dict(**result,mode=mode,case=key,split=split,join=args.join,ticks=ticks,
                 early=max(v[:520]),late=max(v[520:1021]),tail=max(v[1021:]),error=error)
        if command:
            write(folder/'result.json',row)
        require(row==read(folder/'result.json'),'recording changed')
        print(folder.name,row['at'],row['peak'],error,flush=True)
        return row
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows=list(pool.map(one,[(mode,s) for mode in ('auto','manual','fork') for s in samples]))
    for auto,manual in zip(rows[:4],rows[4:8]):
        require(auto['recording']==manual['recording'],'manual chain drift')
    if command:
        write(root/'results.json',rows)
    require(rows==read(root/'results.json'),'different panel')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    inputs(p)
    p.add_argument('--grid',type=Path,required=True)
    p.add_argument('--split',choices=['site','length'],default='site')
    p.add_argument('--join',type=int,default=1)
    measure(p.parse_args())
