"""Remove the fifth input in a saved L09 project and observe a physical branch junction."""
import argparse
import csv
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.transfer_trial import setup,inputs,assemble,read_trace,check_graph,require,run,report
from TimeLearner.limits.plain_project import links_from,links_to
from TimeLearner.limits.plain_trial import signature,ELECTRICAL
from TimeLearner.limits.labelled_reader import properties,verify
from TimeLearner.limits.check_local_variation import substitute


def edit(folder,original,threshold):
    if original=='remove':
        substitute(folder,'','',False,threshold)
        # assemble() also cloned the old (five-input) firing level in the downstream witness.
        for name in ['Model_00.xml','Parameters_00.xml']:
            path=folder/name
            doc=ET.parse(path)
            doc.find('Model/Components/Follower/Components/LTZone/Parameters/Threshold').text=format(threshold,'.17g')
            doc.write(path,encoding='utf-8')
    xml=folder/'Model_00.xml'
    tree=ET.parse(xml)
    root=tree.find('Model')
    links=root.find('Links')
    edges=list(links_from(links))
    if original=='remove':
        match,=[e for e in edges if e[0]=='DatasetMatrix.Generator1' and
                e[2]=='Neuron.Dendrite1_15.ExcSynapse1']
        edges.remove(match)
    if original=='fork':
        names=['Dendrite1_2.ExcChannel','Dendrite2_2.ExcChannel','Dendrite1_1.ExcChannel','Dendrite1_1.ExcChannel']
        outputs=['Output','Output','SumChannelInput','Output']
    else:
        names=['Dendrite1_14.ExcSynapse1','Dendrite1_15.ExcSynapse1','Dendrite1_15.ExcChannel']
        outputs=['Output']*3
    for name,out in zip(names,outputs):
        edges.append(('Neuron.'+name,out,'Recorder','Signals','-1','-1'))
    links_to(links,edges)
    tree.write(xml,encoding='utf-8')
    for path in (xml,folder/'Parameters_00.xml'):
        tree=ET.parse(path)
        fields=tree.find('Model/Components/Recorder/Parameters/SignalNamesCsv')
        fields.text+=','.join(['']+['port'+str(k) for k in range(len(names))])
        tree.write(path,encoding='utf-8')


def measure(a):
    f,m,root,cmd,template=setup(a)
    results=[]
    for case,src in (('original','before/chain09'),('five','L09'),('remove','L09'),('fork','before/fork09')):
        project=a.source.parent/src
        initial=verify(project)
        require(f['target']==initial['target'] and f['binary']==a.binary_sha,'assignment')
        parent=original if case=='remove' else project
        if case=='original':
            original=project
        folder=root/case
        if cmd:
            assemble(project/'project/network',f['target'],folder,template)
            check_graph(folder,json.loads(properties(project/'project')['PacketModel']),'D')
            edit(folder,case,verify(original)['threshold'])
            run(cmd,folder)
        check_graph(folder,json.loads(properties(parent/'project')['PacketModel']),'D')
        fields=ELECTRICAL|{'UseAverageSynapsis','RestingResistance','FBResistance'}
        values,edges=signature(folder/'Model_00.xml',fields)
        require(values==signature(folder/'Parameters_00.xml',fields)[0],'altered parameters')
        rec,v=read_trace(folder,f['target'])
        with (folder/'Signals/trace.csv').open() as stream:
            reader=csv.reader(stream)
            labels=[x.split(' [')[-1].rstrip(']') for x in next(reader)]
            data=dict(zip(labels,zip(*[list(map(float,x)) for x in reader])))
        def signal(k,out='Output'):
            return data['Model.Neuron.Dendrite'+k+'.'+out]
        row=dict(case=case,target=f['target'],binary=f['binary'],events=rec['events'],peak=rec['peak'],
                 trace=rec['recording'],links=len(edges),source=initial['model'])
        if case=='fork':
            x,y,z=signal('1_2.ExcChannel'),signal('2_2.ExcChannel'),signal('1_1.ExcChannel','SumChannelInput')
            error=max(abs((a+b)*.5-c) for a,b,c in zip(x,y,z))
            row.update(junction_error=error,main=max(x),side=max(y),average=max(z),
                       downstream=max(signal('1_1.ExcChannel')))
            require(max(x)>min(x) and max(y)>min(y) and x!=y and error<1e-10,'branch averaging mismatch')
        else:
            x,y=signal('1_14.ExcSynapse1'),signal('1_15.ExcSynapse1')
            row.update(site14=max(x),site15=max(y))
            require(max(x)>0 and (x==y if case=='five' else max(y)==0),'synaptic drive')
            if case=='original':
                before=values,edges,data
            if case=='remove':
                require(before==(values,edges,data),'removal failed to restore parent')
        results.append(row)
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    inputs(p)
    a=p.parse_args()
    from TimeLearner.limits.areas import table
    table(a.output/('measured.csv' if a.exe else 'replay.csv'),measure(a))
