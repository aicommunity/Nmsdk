"""Two independent UNet instances with an explicit inhibitory return connector."""
from campaign import *

def network(folder,hz,f,feedback):
    groups['Reflex']=[('Motor',1,0,2 if feedback else 1,0,1),('Renshaw',3,0,1,0,1)]
    project(folder,'Reflex',hz)
    ini=folder/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0').replace(b'<CalculationMode>1',b'<CalculationMode>3'))
    ui=read(folder/'Interface.xml')
    list(ui.iter('graph_0'))[1].find('AxisYName').text='U, a.u.'
    save(folder/'Interface.xml',ui)
    model=read(folder/'Model_00.xml')
    comp=model.find('Model/Components')
    setp(comp.find('PGenerator'),Frequency=float(f),Delay=.1,Coord='4 5 0')
    setp(comp.find('Recorder'),Coord='48 9 2')
    for cell,pos in [('Motor','17 5 1'),('Renshaw','32 14 1')]:
        unit=comp.find(cell)
        setp(unit,Coord=pos,UseGeneratorInertia=True,ModelVariant=1,ThresholdOn=.0117,ThresholdOff=0.,PositiveRestPotential=1.)
    if feedback:
        p=xml.SubElement(comp.find('Motor/Parameters'),'SynapseSites',Type='simplevector',Size='2',elemType='int',PType='257',IoType='33')
        p.text='1 -1'
    links=model.find('Model/Links')
    links.clear()
    def link(src,name,*dest):
        entry=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(entry,'Item',Type='ULinkSide',Index='-1',Name=name).text=src
        for t,k in dest:xml.SubElement(entry,'Connector',Type='ULinkSide',Index='-1',Name=k).text=t
    rec=('Recorder','InputMatrixData')
    link('PGenerator','Output',('Motor','Input'),rec)
    link('Motor','Signal',('Renshaw','Input'),rec)
    link('Renshaw','Signal',*([('Motor','ReturnInput')] if feedback else []),rec)
    for n in ('Motor','Renshaw'):link(n,'Output',rec)
    links.attrib.update({'Type':'ULinksList','Size':str(len(links))})
    save(folder/'Model_00.xml',model)
    model.tag='SaveProperties'
    model.find('Model').remove(links)
    save(folder/'Parameters_00.xml',model)

def cross(base):
    records=[]
    hz=4000
    for f in (20,50):
        for feedback in (False,True):
            for rep in (1,2):
                key=f'Reflex-{f}-{int(feedback)}'
                d=base/key/str(rep)
                if not (d/'verified').exists():
                    network(d,hz,f,feedback)
                    execute(exe,d,['-s','-t','0.6','-S','-x'],d/'run.log')
                data=load(d,'PGenerator.Output')
                edge=np.flatnonzero(data[:,2]>0)[0]
                times=(np.arange(len(data))-edge)/hz
                for cell in ('Motor','Renshaw'):
                    values=load(d,cell+'.Output')
                    level=load(d,cell+'.Signal')
                    on=np.flatnonzero(values[:,3]>0)
                    assert len(data)==2400 and len(on)>0 and np.isfinite(values).all()
                    t=(times[on]+values[on,4])*1000
                    records.append([f,int(feedback),rep,cell,len(on),t[0],1000/np.diff(t).mean() if len(on)>1 else None,' '.join('%.9f'%x for x in t)])
                    data=np.column_stack([data,values[:,2:],level[:,2]])
                if rep==1:
                    prev=data
                    np.savetxt(root/f'Results/Traces/{key}.csv.gz',data,delimiter=',',header='tick,start_s,input,motor_au,motor_event,motor_offset,motor_level,renshaw_au,renshaw_event,renshaw_offset,renshaw_level',comments='')
                else:assert np.array_equal(data,prev)
                print(key,rep,records[-2][4],records[-1][4],flush=True)
                (d/'verified').write_text('complete')
    table('Results/Reflex','frequency_Hz feedback repeat cell count first_ms mean_Hz events_ms',records)
if __name__=='__main__':cross(Path(sys.argv[1]).resolve())
