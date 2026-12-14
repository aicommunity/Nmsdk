"""Generate the grouped experiments in a new directory. Python 3 + lxml."""
from pathlib import Path
from copy import deepcopy
from lxml import etree as xml
import sys

samples = Path('Bin/Configs/SpikeSamples/NM-Neurons')
template = samples/'LIF-Neuron'
colors = [-14852024, -2857687, -16744320, -8804163, -2111731]
groups = {'Fig5':[('IaF',1,0,1,2,1), ('CSNM',1,0,1,3,0.3)]}
for n in range(1,5):
    groups[f'Fig6_S{n}']=[(f'S{n}D{d}',n,d,1,1,1) for d in range(4)]
for m in (1,6):
    groups[f'Fig7_K{m}']=[(f'Syn{k}',1,3,k,1,1) for k in range(m,m+5)]
for n in (1,2):
    groups[f'Fig8_S{n}']=[(f'S{n}D{d}',n,d,1,0,1) for d in range(4)]

def read(file):
    return xml.fromstring(file.read_bytes(),xml.XMLParser(encoding='windows-1251',remove_blank_text=True))

def save(file,root):
    xml.indent(root,space='\t')
    file.write_bytes(xml.tostring(root,encoding='windows-1251',xml_declaration=False,pretty_print=True))

def project(folder,group,hz):
    folder.mkdir(parents=True,exist_ok=False)
    cases=groups[group]
    ini=(template/'project.ini').read_bytes().replace(b'>2000<',f'>{hz}<'.encode())
    ini=ini.replace(b'Autocreated configuration',group.encode()).replace(b'<MinInterstepsInterval>1',b'<MinInterstepsInterval>0')
    (folder/'project.ini').write_bytes(ini)
    model=read(template/'Model_00.xml')
    comp=model.find('Model/Components')
    gen=comp.find('PGenerator')
    comp.clear()
    comp.append(gen)
    gen.find('Parameters/Delay').text='0.1'
    gen.find('Parameters/PulseLength').text='0.001'
    gen.find('Parameters/Coord').text=f'4 {4+6*(len(cases)//2)-3} 0'
    links=model.find('Model/Links')
    links.clear()
    links.attrib.update({'Type':'ULinksList','Size':str(len(cases)+1)})
    def link(source,targets):
        entry=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(entry,'Item',Type='ULinkSide',Index='-1',Name='Output').text=source
        for dest,prop in targets:
            xml.SubElement(entry,'Connector',Type='ULinkSide',Index='-1',Name=prop).text=dest
    stats=[('Recorder','InputMatrixData')]
    link('PGenerator',[(c[0],'Input') for c in cases]+stats)
    for i,(name,ns,nd,k,mode,gain) in enumerate(cases):
        item=xml.SubElement(comp,name,Class='NArticleNeuron')
        params=xml.SubElement(item,'Parameters')
        for tag,val in dict(Ns=ns,Nd=nd,Nsyn=k,Mode=mode,Gain=gain,Coord=f'18 {4+6*i} 1').items():
            typ={'Gain':'d','Coord':'MVector<d>'}.get(tag,'i')
            node=xml.SubElement(params,tag,Type=typ,PType='257',IoType='17')
            if tag=='Coord':node.set('Size','3')
            node.text=str(val)
        xml.SubElement(item,'Components')
        link(name,stats)
    rec=read(samples/'NM-PN-01-Neuron-1M1St1In1/model.xml').find('.//StatisticDoubleMatrix')
    rec.tag='Recorder'
    rec.find('Parameters/Coord').text=f'32 {4+6*(len(cases)//2)-3} 2'
    comp.append(rec)
    comp.set('Size',str(len(comp)))
    save(folder/'Model_00.xml',model)
    model.tag='SaveProperties'
    model.find('Model').remove(links)
    save(folder/'Parameters_00.xml',model)
    ui=read(template/'Interface.xml')
    ui.find('UGEngineControllWidget.UWatch/FormPosition/Top').text='80'
    ui.find('UGEngineControllWidget.UWatch/FormPosition/Left').text='110'
    for j,g in enumerate(ui.iter('graph_0')):
        base=g.find('serie_0')
        for e in list(g):
            if e.tag.startswith('serie_'):g.remove(e)
        names=[c[0] for c in cases] if j else ['PGenerator']
        for field,value in {'ChartTitle': group if j else 'Input','AxisYName':'V' if j else 'Pulse',
                            'AxisXmax':0.4,'AxisXrange':0.4,'AxisYmin':-0.11 if j else -0.1,
                            'AxisYmax':(0.19 if group.startswith('Fig7') else 0.035 if group.startswith('Fig6') else -0.05) if j else 1.1,
                            'SeriesCount':len(names)}.items():
            g.find(field).text=str(value)
        for i,name in enumerate(names):
            e=deepcopy(base)
            e.tag=f'serie_{i}'
            for field,value in dict(SerieName=f'{name}: Output(0, 0)',SerieNameProperty='Output',
                                    SerieNameComponent=name,SerieYShift=0,SerieColor=colors[i],SerieWidth=2).items():
                e.find(field).text=str(value)
            g.append(e)
    save(folder/'Interface.xml',ui)

if __name__=='__main__':
    for group in groups:
        project(Path(sys.argv[1])/group,group,8000)
