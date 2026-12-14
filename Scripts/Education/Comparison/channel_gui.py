"""Two channels in a private, offscreen copy of the experiment with one shared input."""
from channel_timing import base,xml,Path,execute,read,save,deepcopy,prepare,os,sys,setp,sha
from parallel_parents import write

def make(d):
    prepare(d,'mixed',True)
    p=d/'project.ini'
    p.write_bytes(p.read_bytes().replace(b'TimeStep>2000<',b'TimeStep>8000<'))
    for name in ('Model_00.xml','Parameters_00.xml'):
        doc=read(d/name)
        comp=doc.find('Model/Components')
        comp.remove(comp.find('Reference'))
        comp.remove(comp.find('Late'))
        comp.set('Size',str(len(comp)))
        setp(comp.find('PGenerator'),Delay=.96)
        for tag,num,y in [('Sequential','Pulse',5),('Midpoint','Linear',23)]:
            n=comp.find(tag)
            n.tag=num
            setp(n,Coord=f'30 {y} 1')
            setp(n.find('Components/Dendrite1_1/Components/ExcChannel'),InhibitionCoeff=2.)
        links=doc.find('Model/Links')
        if links is not None:
            pg=next(x for x in links if x.findtext('Item')=='PGenerator')
            late=next(x for x in links if x.findtext('Item')=='Late')
            for x in list(pg.findall('Connector')):
                if x.text=='Reference':pg.remove(x)
            for x in late.findall('Connector'):
                if x.get('Name')=='SynapticInputs':pg.append(x)
            links.remove(late)
            for link in links:
                for x in link:
                    x.text=x.text.replace('Sequential','Pulse').replace('Midpoint','Linear')
            links.set('Size',str(len(links)))
        save(d/name,doc)
    f=d/'Interface.xml'
    ui=xml.fromstring(f.read_bytes(),xml.XMLParser(encoding='UTF-8',remove_blank_text=True))
    inp,graph=list(ui.iter('graph_0'))
    cond=next(ui.iter('graph_1'))
    for g,title,prop,lo,hi,axis in [(graph,'Потенциал возбуждающего канала','Output',-1.03,-.58,'U, у.е.'),
                                   (cond,'Суммарная проводимость','SumSynapticInput',-1e-9,1e-7,'G, См')]:
        for key,v in dict(ChartTitle=title,AxisYmin=lo,AxisYmax=hi,AxisYName=axis,SeriesCount=2).items():
            g.find(key).text=str(v)
        g.remove(g.find('serie_2'))
        for i,k in enumerate(['Pulse','Linear']):
            addr=k+'.Dendrite1_1.ExcChannel'
            s=g.find('serie_'+str(i))
            for key,v in dict(SerieName=f'{addr}: {prop}(0, 0)',SerieNameProperty=prop,SerieNameComponent=addr,
                              SerieWidth=3,SerieColor=[-2857687,-14852024][i]).items():
                s.find(key).text=str(v)
    xml.indent(ui,space='\t')
    f.write_bytes(xml.tostring(ui,encoding='UTF-8',xml_declaration=False,pretty_print=True))

def run(folder):
    d=folder.resolve()
    make(d)
    tools=Path('.lab/diagnostics/Bin/Platform/Win').resolve()
    gui=tools/'ChannelFinalNeuroModeler.exe'
    console=Path('.lab/production/Bin/Platform/Win/ChannelFinalNeuroModelerConsole.exe').resolve()
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(tools/'lib/fonts'),NMSDK_EDUCATION_CAPTURE=str(d))
    rows=[]
    def check(stage,prog):
        for name in ('Model_00.xml','Parameters_00.xml'):
            comp=read(d/name).find('Model/Components')
            for label,cls in [('Pulse','NPSynExcChannel'),('Linear','NCSynExcChannel')]:
                c=comp.find(label+'/Components/Dendrite1_1/Components/ExcChannel')
                assert c.get('Class')==cls
                assert c.findtext('Parameters/SynapticInputMode')=='2'
                assert float(c.findtext('Parameters/InhibitionCoeff'))==2.
                rows.append([stage,name,label,cls,2,2,sha(prog.read_bytes())])
        assert not any(line.startswith(b'E') for line in (d/(stage+'.log')).read_bytes().splitlines())
    for i in [1,2,3]:
        stage='console'+str(i)
        execute(console,d,['-s','-t','0.001','-S','-x'],d/(stage+'.log'))
        check(stage,console)
    execute(gui,d,[],d/'save.log',dict(env,NMSDK_EDUCATION_SAVE_COPY='1'))
    check('save',gui)
    execute(gui,d,['-s','-t','1'],d/'reopen.log',env)
    check('reopen',gui)
    for name in ['scheme1.png','watch.png','window.png']:assert (d/name).stat().st_size>10000
    write('Channels-GUI','stage file path class input_mode inhibition executable_sha256',rows)
if __name__=='__main__':run(Path(sys.argv[1]))
