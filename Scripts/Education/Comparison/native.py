"""Assemble ordinary PulseLib neurons with explicit segments, channels, synapses and links."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import project,groups,read,save,template,xml,deepcopy,samples,colors
from run import execute

def setp(node, **kwargs):
    for k,v in kwargs.items():
        p=node.find('Parameters/'+k)
        if p is None:
            p=xml.SubElement(node.find('Parameters'),k,Type='b' if isinstance(v,bool) else 'i' if isinstance(v,int) else 'd',PType='257',IoType='17')
        p.text=str(int(v) if isinstance(v,bool) else v)
def assemble(folder, group, hz, cases, series='C4',bio2=False, detail=False, reference=True):
    groups[group]=[(item['id'],item['Ns'],item['Nd'],item['Nsyn'],item['Mode'],item['Gain']) for item in cases]
    project(folder,group,hz)
    ini=folder/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0').replace(b'<CalculationMode>1',b'<CalculationMode>3'))
    model=read(folder/'Model_00.xml')
    comp=model.find('Model/Components')
    rec=comp.find('Recorder')
    comp.remove(rec)
    links=model.find('Model/Links')
    links.clear()
    outputs={}
    def link(src,name,dst,prop):
        outputs.setdefault((src,name),[]).append((dst,prop))
    def record(src,name='Output'):link(src,name,'Recorder','InputMatrixData')
    record('PGenerator')
    src=read(template/'Model_00.xml').find('Model/Components')
    gen=comp.find('PGenerator')
    stimulus=cases[0].get('stimulus',{})
    setp(gen,Delay=stimulus.get('start',.1),PulseLength=stimulus.get('width',.001),**({'Frequency':stimulus['frequency']} if 'frequency' in stimulus else {}))
    if bio2:bio=read(samples/'CableModel/CableNeuronMulti_CSNM_Nd/Model_00.xml').find('Model/Components/PNeuron')
    else:bio=src.find('PNeuron2')
    watch=[]
    for i,c in enumerate(cases):
        name=c['id']
        opts=c.get('properties',{})
        ns,nd,k,mode,gain=[c[t] for t in ('Ns','Nd','Nsyn','Mode','Gain')]
        item=comp.find(name)
        iaf=mode==2
        y=4+7*i
        comp.remove(item)
        uid='N'+name
        n=deepcopy(src.find('IaFNeuron') if iaf else bio)
        n.tag=uid
        setp(n,Coord=f'18 {y} 1',NumSomaMembraneParts=ns,NumDendriteMembranePartsVec=' '.join(map(str,[nd]+[0]*(ns-1))))
        n.find('Parameters/NumDendriteMembranePartsVec').set('Size',str(ns))
        parts=n.find('Components')
        old=deepcopy(parts.find('Soma1'))
        parts.remove(parts.find('Soma1'))
        zone=parts.find('LTZone')
        aligned=series!='C1'
        if aligned:
            setp(zone,Threshold=2 if mode==1 else opts.get('ThresholdOn',-.055),ThresholdOff=opts.get('ThresholdOff',-.1),
                 UseAveragePotential=opts.get('UseAveragePotential',True))
            if not iaf:
                setp(parts.find('PosGenerator'),Amplitude=opts.get('PositiveRestPotential',.93))
                setp(parts.find('NegGenerator'),Amplitude=opts.get('NegativeRestPotential',-1.))
        if series=='C5-grid' and iaf:
            zone.set('Class','NPulseLTZoneIaFGrid')
            setp(n,LTZoneClassName='NPulseLTZoneIaFGrid')
        if opts.get('UseGeneratorInertia') and not iaf:
            zone.set('Class','NPLTZone')
            setp(n,LTZoneClassName='NPLTZone')
            setp(zone,UseSpikeStabilizer=False,UseLTZIntegtation=True,TimeConstant=opts.get('GeneratorTimeConstant',.005))
        for j in range(ns+nd):
            soma=j>=nd
            tag='Soma'+str(j-nd+1) if soma else 'Dendrite1_'+str(nd-j)
            path=uid+'.'+tag
            part=deepcopy(old)
            part.tag=tag
            setp(part,Coord=f'{6+9*min(j,nd)} {5+9*max(0,j-nd)} 1',NumExcitatorySynapses=k if j==0 else 1)
            if aligned:setp(part,FeedbackGain=opts.get('FeedbackCoefficient',2.))
            children=part.find('Components')
            if soma:link(uid+'.LTZone','Output',path,'InputFeedbackSignal')
            for sign in (('Exc',) if iaf else ('Exc','Inh')):
                channel=sign+'Channel'
                ch=children.find(channel)
                if aligned:
                    if iaf:setp(ch,Cm=opts.get('IaFCm',250e-12),TauM=.01,VReset=-.1,VResetEnable=True,SynapticInputCoeff=.07)
                    else:
                        r=opts.get('MembraneResistance',1e7)
                        setp(ch,Resistance=r,FBResistance=opts.get('FeedbackResistance',1e7),RestingResistance=r,
                             Capacity=(opts.get('DendriteCapacity') if not soma else 0) or opts.get('MembraneCapacity',1e-9),
                             UseAverageSynapsis=False)
                if opts.get('ZeroInitialChannels') and not iaf:
                    if series=='C5-grid':raise ValueError('Grid channels use InitialContribution instead')
                    ch.set('Class','NPulseChannelZeroStart')
                    setp(part,**{channel+'ClassName':'NPulseChannelZeroStart'})
                if series=='C5-grid':
                    kind='NPulseChannelIaFGrid' if iaf else 'NPulseChannelGrid'
                    ch.set('Class',kind)
                    setp(part,**{channel+'ClassName':kind})
                    if iaf:setp(ch,SpikeThreshold=-.055)
                    else:
                        rest=-1. if sign=='Exc' else .93
                        init=rest-.03 if sign=='Exc' and mode==3 and soma else rest
                        setp(ch,RestContribution=rest,InitialContribution=init,UpstreamSegment=0<j<=nd)
                if not iaf:
                    if 0<j<=nd:source=uid+'.Dendrite1_'+str(nd-j+1)+'.'+channel
                    else:source=uid+('.NegGenerator' if sign=='Exc' else '.PosGenerator')
                    link(source,'Output',path+'.'+channel,'ChannelInputs')
                if soma:link(path+'.'+channel,'Output',uid+'.LTZone','Inputs')
                if detail:record(path+'.'+channel)
                proto=children.find(sign+'Synapse1')
                for extra in list(children):
                    if extra.tag.startswith(sign+'Synapse') and extra is not proto:children.remove(extra)
                for idx in range(k if j==0 and sign=='Exc' else 1):
                    syn=proto if idx==0 else deepcopy(proto)
                    syn.tag=sign+'Synapse'+str(idx+1)
                    if idx:children.insert(idx,syn)
                    if aligned:
                        setp(syn,UsePulseSignal=False,Resistance=opts.get('SynapseResistance',2e7)/gain,
                             UsePresynapticInhibition=opts.get('UsePresynapticInhibition',False),
                             InhibitionCoeff=opts.get('InhibitionCoeff',1.),SecretionTC=opts.get('SecretionTC',.001),
                             DissociationTC=opts.get('DissociationTC',.005))
                    if c.get('clipped'):setp(syn,UseClippedInhibition=True)
                    dest=path+'.'+syn.tag
                    link(dest,'Output',path+'.'+channel,'SynapticInputs')
                    if j==0 and sign=='Exc':
                        link('PGenerator','Output',dest,'Input')
                        if detail and not idx:record(dest)
            children.set('Size',str(len(children)))
            parts.insert(j,part)
        parts.set('Size',str(len(parts)))
        if series=='C0':
            # Leave only display coordinates. Factory settings, including the
            # input port mode, have priority over the adapted project template.
            for params in n.iter('Parameters'):
                for field in list(params):
                    if field.tag!='Coord':params.remove(field)
        comp.append(n)
        record(uid+'.LTZone','OutputPotential')
        record(uid+'.LTZone')
        watch.append((uid+'.LTZone','OutputPotential'))
        if reference:
            setp(item,Coord=f'34 {y} 1',**opts)
            comp.append(item)
            link('PGenerator','Output',name,'Input')
            record(name)
            if detail:
                for prop in ['Channels','Conductance','Transmitter','Signal']:record(name,prop)
            watch.append((name,'Output'))
    setp(rec,Coord=f'52 {4+7*(len(cases)//2)} 2')
    comp.append(rec)
    comp.set('Size',str(len(comp)))
    for (src,prop),targets in outputs.items():
        entry=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(entry,'Item',Type='ULinkSide',Index='-1',Name=prop).text=src
        for dest,slot in targets:xml.SubElement(entry,'Connector',Type='ULinkSide',Index='-1',Name=slot).text=dest
    links.attrib.update({'Type':'ULinksList','Size':str(len(links))})
    save(folder/'Model_00.xml',model)
    model.tag='SaveProperties'
    model.find('Model').remove(links)
    save(folder/'Parameters_00.xml',model)
    ui=read(folder/'Interface.xml')
    for graph in list(ui.iter('graph_0'))[1:]:
        graph.find('AxisYName').text='U, a.u.'
        base=graph.find('serie_0')
        for s in list(graph):
            if s.tag.startswith('serie_'):graph.remove(s)
        graph.find('SeriesCount').text=str(len(watch))
        for j,(obj,prop) in enumerate(watch):
            s=deepcopy(base)
            s.tag=f'serie_{j}'
            for key,v in dict(SerieName=f'{obj}: {prop}(0, 0)',SerieNameProperty=prop,SerieNameComponent=obj,SerieColor=colors[j%len(colors)]).items():s.find(key).text=str(v)
            graph.append(s)
    if len(cases)==1:
        graph=list(ui.iter('graph_0'))[1]
        graph.find('AxisYmin').text='-0.125'
        graph.find('AxisYmax').text='-0.04' if cases[0]['Mode']==2 else '0.085'
        # Keep the second tab for synchronized comparison and internal states.
        if group.endswith('Comparison'):
            if name=='Slow':
                graph.find('AxisYmin').text='0'
                graph.find('AxisYmax').text='0.035'
            page=graph.getparent()
            page.find('GridRowCount').text='2'
            page.find('GraphCount').text='2'
            lower=deepcopy(graph)
            lower.tag='graph_1'
            lower.find('ChartTitle').text='Synapse and output'
            lower.find('AxisYName').text='Level'
            lower.find('AxisYmin').text='-0.1'
            lower.find('AxisYmax').text='1.1'
            lower.find('SeriesCount').text='3'
            lower.append(deepcopy(lower.find('serie_1')))
            sources=[('N'+name+'.LTZone','Output'),(name,'Signal'),(name,'Transmitter')]
            for j,(obj,prop) in enumerate(sources):
                line=lower.findall('*')[len(lower)-3+j]
                assert line.tag.startswith('serie_')
                line.tag='serie_'+str(j)
                for key,value in dict(SerieName=f'{obj}: {prop}(0, 0)',SerieNameProperty=prop,SerieNameComponent=obj,SerieColor=colors[j]).items():
                    line.find(key).text=str(value)
            page.insert(page.index(graph)+1,lower)
        for f in ('Model_00.xml','Parameters_00.xml'):
            doc=read(folder/f)
            items=doc.find('Model/Components')
            positions=[('PGenerator','5 12 0'),('N'+name,'23 4 1'),('Recorder','42 12 2')]
            if reference:positions.append((name,'23 20 1'))
            for n,pos in positions:
                setp(items.find(n),Coord=pos)
            save(folder/f,doc)
    save(folder/'Interface.xml',ui)

if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    exe=Path('.lab/sandbox/Bin/Platform/Win/NeuroModelerConsole.exe').resolve()
    cases=[dict(id=name,Ns=ns,Nd=nd,Nsyn=k,Mode=mode,Gain=gain) for name,ns,nd,k,mode,gain in [('IaF',1,0,1,2,1),('One',1,0,1,1,1),('Multi',2,2,1,1,1),('Ten',1,3,10,1,1)]]
    assemble(dest,'Fig7_Pilot',8000,cases,detail=True,reference=False)
    execute(exe,dest,['-s','-t','0.2','-S','-x'],dest/'console.log')
    for file in sorted(dest.rglob('*.txt'))[:40]:print(file.name,file.stat().st_size)
