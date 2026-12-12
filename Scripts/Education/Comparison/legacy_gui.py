"""Make small interactive copies. Preserve the network settings through three save cycles."""
import os,sys,shutil,csv,json
from pathlib import Path
from native import setp,read,save,deepcopy,execute
from campaign import root,exe,table
import historical,legacy_networks,n01

def configure(d,key):
    if key=='N01Branch':
        b=json.loads(n01.spec.read_text())['batches'][0]
        b['group']=key
        # A single stimulus in the one-second GUI window. Keep the
        # first 400 ms identical to the comparison with SimpleNeuronTest.
        b['cases'][0]['stimulus']['frequency']=.05
        n01.prepare(d,b,8000)
        duration=1.
        panels=[('Small1','Threshold input'),('Small1','Discharges')]
        positions={'PGenerator':(3,14),'NSmall1':(23,5),'Small1':(23,23)}
    elif key=='N02Size':
        b=json.loads(historical.spec.read_text())['batches'][-1]
        b['group']=key
        b['cases']=[b['cases'][0],b['cases'][3]]
        historical.prepare(d,b,8000)
        duration=.7
        panels=[('L1','One soma segment'),('L4','Four soma segments')]
        positions={'PGenerator':(4,14),'NL1':(21,3),'L1':(21,11),'NL4':(21,19),'L4':(21,27)}
    else:
        n03=key=='N03Capacity'
        b=next(v for v in json.loads(legacy_networks.spec.read_text())['batches'] if v['group']==('N03T300' if n03 else 'N05F50K1'))
        b['group']=key
        duration=b['stop_s']
        if n03:b['cases']=b['cases'][1:]
        legacy_networks.prepare(d,b,4000 if n03 else 8000)
        if n03:
            panels=[('Mixed','Dendrite 1 nF, soma 100 nF'),('Slow','Dendrite and soma 100 nF')]
            positions={'StartPattern':(3,14),'PGenerator':(19,14),'NMixed':(36,3),'Mixed':(36,11),'NSlow':(36,19),'Slow':(36,27)}
        else:
            panels=[('Motor','Motoneuron'),('Renshaw','Renshaw cell')]
            positions={'PGenerator':(3,14),'NMotor':(19,5),'Motor':(19,23),'NRenshaw':(34,6),'Renshaw':(34,22)}
    for fn in ['Model_00.xml','Parameters_00.xml']:
        tree=read(d/fn)
        comp=tree.find('Model/Components')
        comp.remove(comp.find('Recorder'))
        comp.set('Size',str(len(comp)))
        for uid,(x,y) in positions.items():setp(comp.find(uid),Coord=f'{x} {y} {0 if uid in ["StartPattern","PGenerator"] else 1}')
        links=tree.find('Model/Links')
        if links is not None:
            for entry in list(links):
                for dest in entry.findall('Connector'):
                    if dest.text=='Recorder':entry.remove(dest)
                if len(entry)==1:links.remove(entry)
            links.set('Size',str(len(links)))
        save(d/fn,tree)
    ui=read(d/'Interface.xml')
    inputplot,first=list(ui.iter('graph_0'))
    page=first.getparent()
    page.find('GridRowCount').text='2'
    page.find('GraphCount').text='2'
    second=deepcopy(first)
    second.tag='graph_1'
    page.insert(page.index(first)+1,second)
    for plot in (inputplot,first,second):
        plot.find('AxisXmax').text=str(duration)
        plot.find('AxisXrange').text=str(duration)
        plot.find('AxisYmin').text='-0.1'
        plot.find('AxisYmax').text='1.1'
        plot.find('AxisYName').text='Level'
    for g,(uid,label) in zip([first,second],panels):
        g.find('ChartTitle').text=label
        base=g.find('serie_0')
        for s in list(g):
            if s.tag.startswith('serie_'):g.remove(s)
        g.find('SeriesCount').text='2'
        tracks=[('N'+uid+'.LTZone','Output',-14852024),(uid,'Signal',-2857687)]
        if key=='N01Branch' and g is first:
            tracks=[('N'+uid+'.LTZone','OutputPotential',-14852024),(uid,'GeneratorTrace',-2857687)]
            g.find('AxisYName').text='U, a.u.'
            g.find('AxisYmin').text='-25'
            g.find('AxisYmax').text='12'
        if key=='N03Capacity':
            tracks=[('N'+uid+'.Dendrite1_1.ExcChannel','Output',-14852024),(uid,'Channels',-2857687)]
            g.find('AxisYName').text='U, a.u.'
            g.find('AxisYmin').text='-1.001' if uid=='Mixed' else '-1.0001'
            g.find('AxisYmax').text='-0.97' if uid=='Mixed' else '-0.997'
        for i,(name,prop,color) in enumerate(tracks):
            s=deepcopy(base)
            s.tag=f'serie_{i}'
            for k,v in dict(SerieName=f'{name}: {prop}(0, 0)',SerieNameProperty=prop,SerieNameComponent=name,SerieColor=color,SerieWidth=2).items():
                s.find(k).text=str(v)
            g.append(s)
    save(d/'Interface.xml',ui)
    return duration

def selected(file):
    model=read(file).find('Model')
    fields=['SynapseSites','MaskInhibitionCoefficients','UseClippedInhibition','UsePresynapticInhibition',
            'DendriteCapacity','MembraneCapacity','InhibitionCoeff','Threshold','ThresholdOff','ThresholdOn',
            'FeedbackResistance','FeedbackGain','FeedbackCoefficient','FeedbackResistance','SynapseResistance',
            'Capacity','TimeConstant','UseSpikeStabilizer','Delay','PatternDuration','PatternFrequency','UsePatternOutput',
            'Ns','Nd','Nsyn','UseLTZIntegtation','UseGeneratorInertia','GeneratorTimeConstant']
    if file.parent.name=='N01Branch':
        fields+=['ModelVariant','StructureBuildMode','Frequency','PositiveRestPotential','NegativeRestPotential']
    result={}
    for e in model.iter():
        if e.tag in fields and e.text and e.text.strip():
            key=e.getroottree().getpath(e)
            if e.tag=='TimeConstant' and '/LTZone/' not in key:continue
            val=e.text.strip().replace(',','.').replace('true','1').replace('false','0')
            result[key]=tuple(map(float,val.split()))
    return result

def capture(base,key):
    d=base/key
    duration=configure(d,key)
    dest=base/'Inputs'/key
    shutil.copytree(d,dest)
    src=selected(d/'Model_00.xml')
    rows=[]
    def compare(stage):
        current=selected(d/'Model_00.xml')
        for path,v in src.items():
            assert current.get(path)==v,(key,stage,path,v,current.get(path))
        rows.append([key,stage,len(src),len(current),'PASS'])
    for i in [1,2,3]:
        execute(exe,d,['-s','-t','0.001','-S','-x'],d/f'cycle{i}.log')
        compare('console'+str(i))
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(exe.parent/'lib/fonts'),NMSDK_EDUCATION_CAPTURE=str(d))
    gui=exe.with_name('NeuroModeler.exe')
    execute(gui,d,[],d/'save.log',dict(env,NMSDK_EDUCATION_SAVE_COPY='1'))
    compare('gui')
    execute(gui,d,['-s','-t',str(duration)],d/'reopen.log',env)
    compare('reopen')
    for name in ['scheme1.png','watch.png','window.png']:
        assert (d/name).stat().st_size>10000
    print(key,len(src),flush=True)
    return rows

if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    rows=[]
    if sys.argv[2:]==['N01Branch']:
        table('Results/N01/SaveCycles','project stage settings_checked available status',capture(base,'N01Branch'))
        sys.exit(0)
    for key in ['N02Size','N05Return','N03Capacity']:rows.extend(capture(base,key))
    table('Results/Legacy-Networks/SaveCycles','project stage settings_checked available status',rows)
