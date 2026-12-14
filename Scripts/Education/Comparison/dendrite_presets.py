"""Exercise old registrations and the additional vector-length presets on private XML copies."""
from campaign import groups,project,read,save,xml,Path,sys,exe,execute,hashlib,table,np,root,csv
from campaign import load,os,assemble

def export(d,n,variant,key):
    path=d/'factory.xml'
    assemble(d,'Export',2000,[dict(id='Example',Ns=1,Nd=0,Nsyn=1,Mode=1,Gain=1)])
    env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(d/'factory.tsv'),NMSDK_EDUCATION_HZ='2000',
             NMSDK_EDUCATION_CLASS=key,NMSDK_EDUCATION_EXPORT=str(path))
    if variant=='explicit':env['NMSDK_EDUCATION_LENGTH3']='1'
    execute(exe,d,[],d/'export.log',env)
    return path

def prepare(d,n,variant):
    key=f'NPNeuron{n}x4'+('Dendrites' if variant=='vector' else '')
    path=d.parent/'export'/d.name/'factory.xml'
    groups[key]=[('Cell',n,3,1,1,1)]
    project(d,key,8000)
    ini=d/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0').replace(b'<CalculationMode>1',b'<CalculationMode>3'))
    for fn in ['Model_00.xml','Parameters_00.xml']:
        model=read(d/fn)
        cell=model.find('Model/Components/Cell')
        source=read(path)[0]
        assert source.get('Class')==key
        source.tag='Cell'
        source.find('Parameters/Coord').text=cell.findtext('Parameters/Coord')
        internal=source.find('Links')
        source.remove(internal)
        cell.getparent().replace(cell,source)
        links=model.find('Model/Links')
        if links is not None:
            site=f'Soma{n}' if variant=='legacy' else f'Dendrite{n}_3'
            links[0].find('Connector').text='Cell.'+site+'.ExcSynapse1'
            item=links[1].find('Item')
            item.text='Cell.LTZone'
            item.set('Name','OutputPotential')
            for edge in list(internal):
                for elem in edge:elem.text='Cell.'+elem.text
                links.append(edge)
            links.set('Size',str(len(links)))
        save(d/fn,model)
    ui=read(d/'Interface.xml')
    for g in list(ui.iter('graph_0'))[1:]:
        g.find('AxisYName').text='U, a.u.'
        s=g.find('serie_0')
        s.find('SerieNameComponent').text='Cell.LTZone'
        s.find('SerieNameProperty').text='OutputPotential'
        s.find('SerieName').text='Cell.LTZone: OutputPotential(0, 0)'
    save(d/'Interface.xml',ui)
    return key

def check(base):
    records=[]
    for n in (1,4):
        pairs={}
        for variant in ['legacy','vector','explicit']:
            d=base/f'{n}-{variant}'
            key=prepare(d,n,variant)
            for cycle in range(1,4):
                execute(exe,d,['-s','-t','0.16','-S','-x'],d/f'cycle{cycle}.log')
                model=read(d/'Model_00.xml').find('Model')
                cell=model.find('Components/Cell')
                assert cell.get('Class')==key
                length=0 if variant=='legacy' else 3
                names={child.tag for child in cell.find('Components')}
                expected={f'Dendrite{i}_{j}' for i in range(1,n+1) for j in range(1,length+1)}
                assert {x for x in names if x.startswith('Dendrite')}==expected,(d,names)
                assert {x for x in names if x.startswith('Soma')}=={f'Soma{i}' for i in range(1,n+1)}
                for f in ('Model_00.xml','Parameters_00.xml'):
                    params=read(d/f).find('Model/Components/Cell/Parameters')
                    assert params.findtext('StructureBuildMode')=='2'
                    assert [int(x) for x in params.findtext('NumDendriteMembranePartsVec').split()]==[length]*n
                edges=sorted((e.find('Item').text,e.find('Item').get('Name'),v.text,v.get('Name'))
                             for e in model.find('Links') for v in e.findall('Connector'))
                site=f'Soma{n}' if not length else f'Dendrite{n}_3'
                assert ('PGenerator','Output',f'Cell.{site}.ExcSynapse1','Input') in edges
                t=np.array(load(d,'Cell.LTZone.OutputPotential'),dtype='<f8')
                x=np.array(load(d,'PGenerator.Output'),dtype='<f8')
                assert len(t)==len(x)>=1280 and np.isfinite(t).all()
                assert np.count_nonzero(x[:1280,-1])==8
                before=np.ptp(t[700:800,-1]);after=np.ptp(t[800:1280,-1])
                assert after>0,(d,after)
                sha=hashlib.sha256(t[:1280,-1].tobytes()).hexdigest()
                sig=(names,edges,sha)
                if cycle==1:pairs[variant]=sig
                assert pairs[variant]==sig
                records.append([key,variant,cycle,n,length,len(expected),len(edges),before,after,sha])
                print(*records[-1][:-1],flush=True)
        assert pairs['vector']==pairs['explicit']
    table('Native-PulseLib/Dendrite-SaveCycles','registration profile cycle soma length dendrite_segments links before_span_au response_span_au potential_sha256',records)

def verify_registry():
    from collections import Counter
    import subprocess,io
    source='8f2ff859df17d35e8190a3dfd9feef1c37b7ce84'
    paths=['Parameters/Factory-Lifecycle','Native-PulseLib/Component-Tree','Native-PulseLib/Model-Variants']
    evidence=[]
    for name in paths:
        path=root/(name+'.csv')
        data=subprocess.check_output(['git','show',source+':'+path.as_posix()]).decode('utf-8-sig')
        prior=Counter(map(tuple,csv.reader(io.StringIO(data))))
        with path.open(encoding='utf-8-sig') as file:now=Counter(map(tuple,csv.reader(file)))
        assert not prior-now,name
        assert all(any(text.startswith(('NPNeuron1x4Dendrites','NPNeuron4x4Dendrites')) for text in row)
                   or (name=='Parameters/Factory-Lifecycle' and row[1].startswith('NArticleNeuron')
                       and row[3] in {'SomaResistance','DendriteFeedbackDepth','AdditionalSomaNegativeOffset','LocateConductanceCuts'} and float(row[4])==0.)
                   for row in now-prior)
        evidence.append([name,source,sum(prior.values())-1,sum(now.values())-1,sum((now-prior).values()),sum((prior-now).values())])
    table('Native-PulseLib/Dendrite-Regression','table original_commit previous current added removed_or_changed',evidence)
    return evidence

def verify(base):
    import gzip
    evidence=verify_registry()
    for n in (1,4):
        for variant in ['legacy','vector','explicit']:
            d=base/f'{n}-{variant}'
            model=read(d/'Model_00.xml').find('Model')
            edges={(e.find('Item').text,e.find('Item').get('Name'),v.text,v.get('Name'))
                   for e in model.find('Links') for v in e.findall('Connector')}
            for i in range(1,n+1):
                for ch in ['ExcChannel','InhChannel']:
                    for j in range(3,0,-1) if variant!='legacy' else ():
                        source_name=f'Cell.Dendrite{i}_{j}.'+ch
                        target_name=(f'Cell.Dendrite{i}_{j-1}.' if j>1 else f'Cell.Soma{i}.')+ch
                        assert (source_name,'Output',target_name,'ChannelInputs') in edges
                    assert (f'Cell.Soma{i}.'+ch,'Output','Cell.LTZone','Inputs') in edges
            out=root/'Results/DendritePresets'/d.name
            out.mkdir(parents=True,exist_ok=True)
            for name in ['Model_00.xml','Parameters_00.xml','Interface.xml','project.ini',
                         'StatisticLog/PGenerator.Output.txt','StatisticLog/Cell.LTZone.OutputPotential.txt']:
                data=(d/name).read_bytes()
                if name.endswith('.txt'):
                    (out/(Path(name).name+'.gz')).write_bytes(gzip.compress(data,mtime=0))
                elif name=='Interface.xml':
                    ui=read(d/name)
                    for i,g in enumerate(ui.iter('graph_0')):
                        g.find('AxisXmax').text=g.find('AxisXrange').text='0.16'
                        g.find('AxisXName').text='Время, с'
                        if i:
                            g.find('AxisYmin').text='-0.04'
                            g.find('AxisYmax').text='0.005'
                            g.find('AxisYName').text='Потенциал, усл. ед.'
                            g.find('ChartTitle').text='Потенциал на входе генератора'
                        else:g.find('ChartTitle').text='Входной импульс'
                    xml.indent(ui,space='\t')
                    (out/name).write_bytes(xml.tostring(ui,encoding='utf-8',pretty_print=True))
                elif name.endswith('.xml'):
                    tree=read(d/name)
                    for uid,pos in [('PGenerator','3 10 0'),('Cell','24 20 1'),('Recorder','45 10 2')]:
                        tree.find('Model/Components/'+uid+'/Parameters/Coord').text=pos
                    save(out/name,tree)
                else:(out/name).write_bytes(data)
    print(evidence)

def gui(base):
    import shutil
    rows=[]
    for n in (1,4):
        name=f'{n}-vector'
        source=root/'Results/DendritePresets'/name
        d=base/name
        d.mkdir(parents=True,exist_ok=False)
        for f in source.iterdir():
            if f.suffix in ['.xml','.ini']:shutil.copyfile(f,d/f.name)
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(exe.parent/'lib/fonts'),NMSDK_EDUCATION_CAPTURE=str(d))
        def signature():
            model=read(d/'Model_00.xml').find('Model')
            edges=sorted((e.find('Item').text,e.find('Item').get('Name'),v.text,v.get('Name'))
                         for e in model.find('Links') for v in e.findall('Connector'))
            return edges,sorted((e.getroottree().getpath(e),e.get('Class')) for e in model.iter() if e.get('Class'))
        before=signature()
        for stage,args,options in [('save',[],dict(env,NMSDK_EDUCATION_SAVE_COPY='1')),('open',['-s','-t','0.16'],env)]:
            execute(exe,d,args,d/(stage+'.log'),options)
            assert signature()==before
            rows.append([name,stage,len(before[0]),len(before[1])])
        for fn in ['scheme1.png','watch.png','window.png']:
            assert (d/fn).stat().st_size>10000
            shutil.copyfile(d/fn,root/'Screenshots'/f'Dendrites{n}-{fn}')
    table('Native-PulseLib/Dendrite-GUI','series stage links objects',rows)

if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    if sys.argv[2:]==['export']:
        for n in (1,4):
            for variant in ('legacy','vector','explicit'):
                path=export(base/'export'/f'{n}-{variant}',n,variant,f'NPNeuron{n}x4'+('Dendrites' if variant=='vector' else ''))
                print(path,path.stat().st_size,flush=True)
    elif sys.argv[2:]==['verify']:verify(base)
    elif sys.argv[2:]==['gui']:gui(base)
    else:
        check(base)
        verify(base)
