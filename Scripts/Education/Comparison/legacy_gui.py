"""Make small interactive copies. Preserve the network settings through three save cycles."""
import os,sys,shutil,csv,json
from pathlib import Path
from native import setp,read,save,deepcopy,execute
from campaign import root,exe,table
import historical,legacy_networks,n01

def configure(d,key):
    if key=='CSNMMethods':
        from midpoint_gui import make
        return make(d)
    if key in ('N05Edges','N05Profile'):
        from native_edges import prepare_case,protocol
        b=next(v for v in json.loads(protocol.read_text(encoding='utf-8'))['batches']
               if v['group']==('Y2021T200K2' if key=='N05Profile' else 'Y2021T350K0') and v['hz']==[8000])
        b['group']=key
        duration=b['stop_s']=1.
        prepare_case(d,b,8000,'mean' if key=='N05Profile' else 'forward')
        panels=[('Motor','Мотонейрон'),('Renshaw','Клетка Реншоу')]
        positions={'PGenerator':(3,14),'NMotor':(19,5),'Motor':(19,23),'NRenshaw':(38,5),'Renshaw':(38,23)}
    elif key in ['N01Branch','N01Nonlinear']:
        b=json.loads(n01.spec.read_text())['batches'][0]
        b['group']=key
        # A single stimulus in the one-second GUI window. Keep the
        # first 400 ms identical to the comparison with SimpleNeuronTest.
        b['cases'][0]['stimulus']['frequency']=.05
        if key=='N01Nonlinear':
            import n01_nonlinear
            n01_nonlinear.prepare(d,b,8000)
            duration=1.
            panels=[('Small1','Потенциал на входе реле'),('Small1','Выходные импульсы')]
        else:
            n01.prepare(d,b,8000)
            duration=1.
            panels=[('Small1','Threshold input'),('Small1','Discharges')]
        positions={'PGenerator':(3,14),'NSmall1':(23,5),'Small1':(23,23)}
    elif key=='N02Tree':
        import n02_dendrites as dend
        b=json.loads(dend.spec.read_text())['batches'][0]
        b['group']=key
        b['cases']=[next(c for c in b['cases'] if c['id']=='Spaced')]
        dend.prepare(d,b,8000)
        duration=1.
        panels=[('Spaced','Вход генератора после фильтрации'),('Spaced','Потенциал тела до фильтрации')]
        positions={f'Pulse{500+50*j}':(3,3+8*j) for j in range(4)}
        positions.update(MuxSpaced=(19,24),NSpaced=(33,6),Spaced=(33,24))
    elif key in ['N02Multi','N02Electric','N02Inputs']:
        import coupling
        multi,electric=json.loads(coupling.protocol.read_text())['batches']
        b=multi if key=='N02Multi' else electric
        b['group']=key
        if key=='N02Multi':
            panels=[('Multi','Вход генератора после фильтрации'),('Multi','Выходные импульсы')]
            positions={'PGenerator':(3,5),'Second':(3,20),'NMulti':(27,5),'Multi':(27,20)}
        elif key=='N02Electric':
            b['cases']=b['cases'][2:]
            panels=[('Driver','Нейрон с химическим входом'),('Receiver','Нейрон с электрическим входом')]
            positions={'StartPattern':(3,14),'PGenerator':(16,14),'NDriver':(30,5),'Driver':(30,23),
                       'NReceiver':(47,5),'Receiver':(47,23),'Zero':(30,14)}
        else:
            b['cases']=b['cases'][:2]
            panels=[('Chem','Химический вход'),('Direct','Электрический вход')]
            positions={'StartPattern':(3,16),'PGenerator':(16,16),'NChem':(35,3),'Chem':(35,12),
                       'NDirect':(35,21),'Direct':(35,30),'Zero':(16,3),'ZeroDirect':(16,30)}
        coupling.prepare(d,b,32000)
        duration=1.
    elif key in ['N02Six','N02Long']:
        import oscillation as osc
        b=json.loads(osc.protocol.read_text())['batches'][0]
        b['group']=key
        label=key[3:]
        b['cases']=[c for c in b['cases'] if c['id'].startswith(label)]
        osc.prepare(d,b,32000)
        duration=1.
        panels=[(label+'A','Первый нейрон пары'),(label+'B','Второй нейрон пары')]
        positions={'PGenerator':(3,14),'N'+label+'A':(21,4),'N'+label+'B':(43,4),
            'Mux'+label+'A':(14,24),label+'A':(25,24),'Mux'+label+'B':(44,24),label+'B':(55,24)}
        if label=='Long':positions.update(CopyLongA=(4,36),CopyLongB=(34,15))
    elif key=='N02Pace':
        import pacemaker as pace
        depth,size=json.loads(pace.protocol.read_text())['batches']
        depth['group']=key
        depth['cases']=[depth['cases'][-1],size['cases'][2]]
        pace.prepare(d,depth,8000,additive=True)
        duration=1.
        panels=[('P14','Обратная связь по всему дендриту'),('P4','Четыре участка тела')]
        positions={'PGenerator':(4,12),'NP14':(28,3),'P14':(28,12),'NP4':(28,31),'P4':(28,21),'RestP4':(4,31)}
    elif key=='N02Rate':
        import n02_frequency as freq
        b=next(q for q in json.loads(freq.description.read_text())['batches'] if q['group']=='FF20')
        b['group']=key
        b['cases']=[b['cases'][0],b['cases'][-1]]
        freq.prepare(d,b,8000)
        duration=1.
        panels=[('L1P1','Один участок тела'),('L4P1','Четыре участка тела')]
        positions={'StartPattern':(3,14),'PGenerator':(18,14),'NL1P1':(34,3),'L1P1':(34,11),'NL4P1':(34,19),'L4P1':(34,27)}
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
        if key=='N05Profile':
            from native_profile import configure as configure_profile
            configure_profile(comp,'full')
        comp.remove(comp.find('Recorder'))
        if key=='N02Inputs':
            # Separate constant sources keep the two independent pairs apart.
            zero=deepcopy(comp.find('Zero'))
            zero.tag='ZeroDirect'
            comp.insert(0,zero)
            links=tree.find('Model/Links')
            if links is not None:
                original=links.find("elem[Item='Zero']")
                direct=deepcopy(original)
                direct.find('Item').text='ZeroDirect'
                for edge in original.findall('Connector'):
                    if 'Direct' in edge.text:original.remove(edge)
                for edge in direct.findall('Connector'):
                    if 'Direct' not in edge.text:direct.remove(edge)
                links.append(direct)
        comp.set('Size',str(len(comp)))
        if key=='N02Tree':
            for j in range(4):
                src=f'A00P{j:02d}'
                name=f'Pulse{500+50*j}'
                comp.find(src).tag=name
                for item in tree.findall('Model/Links/elem/Item'):
                    if item.text==src:item.text=name
        for uid,(x,y) in positions.items():
            obj=comp.find(uid)
            if uid=='MuxSpaced' or (key in ['N02Six','N02Long'] and uid.startswith(('Mux','Copy'))):
                obj.find('Parameters').append(deepcopy(comp.find(('Pulse500' if uid=='MuxSpaced' else 'PGenerator')+'/Parameters/Coord')))
            setp(obj,Coord=f'{x} {y} {0 if obj.get("Class")=="NPGenerator" or uid=="PGenerator" else 1}')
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
        if key in ['N01Nonlinear','N02Tree','N02Rate','N02Pace','N02Six','N02Long','N02Multi','N02Electric','N02Inputs','N05Edges','N05Profile']:
            plot.find('AxisXName').text='Время, с'
            plot.find('AxisYName').text='Уровень'
            if plot is inputplot:plot.find('ChartTitle').text='Входные импульсы'
    if key=='N02Multi':
        base=inputplot.find('serie_0')
        line=deepcopy(base)
        line.tag='serie_1'
        line.find('SerieNameComponent').text='Second'
        line.find('SerieName').text='Second: Output(0, 0)'
        line.find('SerieColor').text='-2857687'
        inputplot.find('SeriesCount').text='2'
        inputplot.append(line)
    if key=='N02Tree':
        base=inputplot.find('serie_0')
        inputplot.remove(base)
        inputplot.find('SeriesCount').text='4'
        for i,col in enumerate([-14852024,-2857687,-11367100,-8388480]):
            s=deepcopy(base)
            s.tag=f'serie_{i}'
            name=f'Pulse{500+50*i}'
            s.find('SerieNameComponent').text=name
            s.find('SerieName').text=name+': Output(0, 0)'
            s.find('SerieColor').text=str(col)
            inputplot.append(s)
    for g,(uid,label) in zip([first,second],panels):
        g.find('ChartTitle').text=label
        base=g.find('serie_0')
        for s in list(g):
            if s.tag.startswith('serie_'):g.remove(s)
        g.find('SeriesCount').text='2'
        tracks=[('N'+uid+'.LTZone','Output',-14852024),(uid,'Signal',-2857687)]
        if key in ['N01Branch','N01Nonlinear'] and g is first:
            tracks=[('N'+uid+'.LTZone','OutputPotential',-14852024),(uid,'GeneratorTrace',-2857687)]
            g.find('AxisYName').text='U, у.е.' if key=='N01Nonlinear' else 'U, a.u.'
            g.find('AxisYmin').text='-25'
            g.find('AxisYmax').text='12'
        if key=='N02Tree':
            tracks=[('NSpaced.LTZone','OutputPotential',-14852024),('Spaced','GeneratorTrace',-2857687)] if g is first else [('Spaced','Output',-2857687)]
            g.find('SeriesCount').text=str(len(tracks))
            g.find('AxisYName').text='U, у.е.'
            g.find('AxisYmin').text='-0.002'
            g.find('AxisYmax').text='0.025'
        if key in ['N02Multi','N02Electric','N02Inputs'] and not (key=='N02Multi' and g is second):
            tracks=[('N'+uid+'.LTZone','OutputPotential',-14852024),(uid,'GeneratorTrace',-2857687)]
            g.find('AxisYName').text='U, у.е.'
            g.find('AxisYmin').text='-0.017'
            g.find('AxisYmax').text='0.004'
        if key=='N02Pace':
            inputplot.find('ChartTitle').text='Внешнее воздействие отключено на всём интервале опыта'
            tracks=[('N'+uid+'.LTZone','OutputPotential',-14852024),(uid,'GeneratorTrace',-2857687)]
            g.find('AxisYName').text='U, у.е.'
            g.find('AxisYmin').text='-0.016'
            g.find('AxisYmax').text='0.002'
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
    if key in ['N01Nonlinear','N02Tree','N02Rate','N02Pace','N02Six','N02Long','N02Multi','N02Electric','N02Inputs','N05Edges','N05Profile']:
        # The Qt watch editor reads UTF-8, independently of Model_00.xml.
        p=d/'Interface.xml'
        p.write_bytes(p.read_bytes().decode('cp1251').encode('utf-8'))
    # The GUI rounds its capture time up to a whole second. Keep the
    # initial discharge in the first one-second window.
    return .4 if key=='N01Nonlinear' else duration

def selected(file):
    model=read(file).find('Model')
    fields=['SynapseSites','MaskInhibitionCoefficients','UseClippedInhibition','UsePresynapticInhibition',
            'DendriteCapacity','MembraneCapacity','InhibitionCoeff','Threshold','ThresholdOff','ThresholdOn',
            'FeedbackResistance','FeedbackGain','FeedbackCoefficient','FeedbackResistance','SynapseResistance',
            'Capacity','TimeConstant','UseSpikeStabilizer','Delay','PatternDuration','PatternFrequency','UsePatternOutput',
            'Ns','Nd','Nsyn','UseLTZIntegtation','UseGeneratorInertia','GeneratorTimeConstant']
    if file.parent.name in ('N05Edges','N05Profile'):
        fields+=['UseMeanConductance','Weight','UseAveragePotential']
    if file.parent.name=='N02Pace':
        fields+=['SomaResistance','AdditionalSomaNegativeOffset','DendriteFeedbackDepth','UseAveragePotential']
    if file.parent.name in ['N01Nonlinear','CSNMMethods','N02Pace','N02Six','N02Long','N02Multi','N02Electric','N02Inputs','N05Edges','N05Profile']:
        fields+=['UpstreamSegment','Amplitude','Resistance','SecretionTC','DissociationTC','ZeroInitialChannels']
    if file.parent.name in ['N01Nonlinear','N01Branch','N02Tree','N02Rate','CSNMMethods','N02Pace','N02Six','N02Long','N02Multi','N02Electric','N02Inputs','N05Edges','N05Profile']:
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
    def wiring():
        model=read(d/'Model_00.xml').find('Model')
        return sorted((e.find('Item').text,e.find('Item').get('Name'),v.text,v.get('Name'))
                      for e in model.find('Links') for v in e.findall('Connector'))
    edges=wiring()
    def compare(stage):
        if key in ('N01Nonlinear','N02Tree','N02Rate','CSNMMethods','N02Pace','N02Six','N02Long','N02Multi','N02Electric','N02Inputs','N05Edges','N05Profile'):assert wiring()==edges,(key,stage,'links')
        if key in ['N01Nonlinear','CSNMMethods','N02Pace','N02Six','N02Long','N02Multi','N02Electric','N02Inputs','N05Edges','N05Profile']:
            tree=read(d/'Model_00.xml')
            old=read(dest/'Model_00.xml')
            def types(doc):
                return sorted((e.getroottree().getpath(e),e.get('Class')) for e in doc.iter() if e.get('Class'))
            assert types(tree)==types(old),(stage,'component classes')
        current=selected(d/'Model_00.xml')
        for path,v in src.items():
            if key=='N02Rate' and stage=='console1' and path.endswith('/PGenerator/Parameters/Frequency'):
                # At 1 ms the burst is active. Only this runtime field
                # changes. The independent PatternFrequency stays at 20.
                assert current[path]==(20.,) and v==(0.,)
                continue
            assert current.get(path)==v,(key,stage,path,v,current.get(path))
        rows.append([key,stage,len(src),len(current),'PASS'])
    for i in [1,2,3]:
        stop='0.65' if key=='N02Rate' and i>1 else '0.001'
        execute(exe,d,['-s','-t',stop,'-S','-x'],d/f'cycle{i}.log')
        compare('console'+str(i))
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(exe.parent/'lib/fonts'),NMSDK_EDUCATION_CAPTURE=str(d))
    gui=Path(os.environ.get('NM_CAPTURE_GUI',exe.with_name('NeuroModeler.exe')))
    execute(gui,d,[],d/'save.log',dict(env,NMSDK_EDUCATION_SAVE_COPY='1'))
    compare('gui')
    execute(gui,d,['-s','-t',str(duration)],d/'reopen.log',env)
    compare('reopen')
    for name in ['scheme1.png','watch.png','window.png']:
        assert (d/name).stat().st_size>10000
    if key=='N05Profile':
        for log in d.glob('*.log'):
            assert not any(line.startswith(b'E') for line in log.read_bytes().splitlines()),log
    print(key,len(src),flush=True)
    return rows

if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    rows=[]
    if sys.argv[2:]==['N02Tree','N02Rate']:
        for key in sys.argv[2:]:rows.extend(capture(base,key))
        table('Results/N02-dendrites/SaveCycles','project stage settings_checked available status',rows)
        sys.exit(0)
    if sys.argv[2:]==['N05Profile']:
        table('Results/2015/Frame/NativeEdges/Profile/GUI','project stage settings_checked available status',capture(base,'N05Profile'))
        sys.exit(0)
    if sys.argv[2:]==['N05Edges']:
        table('Results/2015/Frame/NativeEdges/GUI','project stage settings_checked available status',capture(base,'N05Edges'))
        sys.exit(0)
    if sys.argv[2:]==['N02Multi','N02Electric','N02Inputs']:
        for key in sys.argv[2:]:rows.extend(capture(base,key))
        table('Results/Coupling/SaveCycles','project stage settings_checked available status',rows)
        from coupling import check_reloaded
        check_reloaded(base)
        sys.exit(0)
    if sys.argv[2:]==['N02Six','N02Long']:
        for key in sys.argv[2:]:rows.extend(capture(base,key))
        table('Results/Oscillation/SaveCycles','project stage settings_checked available status',rows)
        sys.exit(0)
    if sys.argv[2:]==['N02Pace']:
        table('Results/Pacemaker/SaveCycles','project stage settings_checked available status',capture(base,'N02Pace'))
        sys.exit(0)
    if sys.argv[2:]==['N01Nonlinear']:
        table('Results/N01-Nonlinear/SaveCycles','project stage settings_checked available status',capture(base,'N01Nonlinear'))
        sys.exit(0)
    if sys.argv[2:]==['N01Branch']:
        table('Results/N01/SaveCycles','project stage settings_checked available status',capture(base,'N01Branch'))
        sys.exit(0)
    for key in ['N02Size','N05Return','N03Capacity']:rows.extend(capture(base,key))
    table('Results/Legacy-Networks/SaveCycles','project stage settings_checked available status',rows)
