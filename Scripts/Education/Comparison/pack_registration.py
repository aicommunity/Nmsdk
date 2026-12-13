"""Compile only the historical registration fragments on the current UNet host."""
from defaults_study import store,path,git,source,write
from asym_study import props
from pathlib import Path
import csv,hashlib,os,re,sys,shutil

base=Path('.lab/packs')
families={'Fast':('53257ef7','f50c5341b9'),'Asym':('35984a2b','780ffc7fee')}
added='NSPNeuronGenPreinh2_5AsymRmD001C1e9'


def header(family,after):
    decl=git(store,'show',after+':Core/NPulseNeuron.cpp')
    fields=props if family=='Asym' else ['SynapseDissociationTC','MembraneCapacity']
    methods=[]
    for f in ['SetUseElementDefaults',*('Set'+p for p in fields),'ApplyElementDefaults']:
        m=re.search(r'(?:void|bool) NPulseNeuron::'+f+r'\([^)]*\)\s*\{.*?\n\}',decl,re.S)
        methods.append(m[0].replace('NPulseNeuron::',''))
    header=Path(__file__).with_name('defaults_study.inc').read_text(encoding='ascii').split('// FACTORY')[0]
    extra=[p for p in fields if p not in ('SynapseDissociationTC','MembraneCapacity')]
    header=header.replace('// METHODS','\n'.join(methods))
    header=header.replace(' unsigned builds',''.join(' UProperty<double,TrialNeuron,ptPubParameter> '+p+'{"'+p+'",this,&TrialNeuron::Set'+p+'};\n' for p in extra)+' unsigned builds')
    header=header.replace('  MembraneCapacity=0.;','  MembraneCapacity=0.;\n'+''.join('  '+p+'=0.;\n' for p in extra))
    return header.replace('TrialNeuron','Trial'+family)


def block(t,mark):
    part,found,_=t.partition(mark)
    assert found,mark
    return re.sub(r'//[^\n]*','',part[part.rindex('n=dynamic_pointer_cast<NPulseNeuron>'):]).strip()


def specs():
    for family,(parent,rev) in families.items():
        before,after=[git(store,'show',r+':'+path) for r in (parent,rev)]
        if family=='Fast':
            combos=re.findall(r'\{"(NSPNeuronGenD[^"]+)",\s*([\d.e+-]+),\s*([\d.e+-]+)\}',after)
            assert len(combos)==8 and 'FastCell kFast' not in before
            for name,tc,cap in combos:
                segment=block(after,'UploadClass(kFast[fi].name')
                segment=segment.replace('kFast[fi].dissoc',tc).replace('kFast[fi].cap',cap)
                assert segment.count('n->Build();')==2
                yield family,name,block(before,'UploadClass("NSPNeuronGen"'),segment,False
        else:
            def names(t):return set(re.findall(r'UploadClass\("([^"]+AsymRm[^"]*)"',t))
            assert len(names(after))==9 and names(after)-names(before)=={added}
            for name in sorted(names(after)):
                mark='UploadClass("'+name+'"'
                segment=block(after,mark)
                if name==added:
                    previous=block(before,'UploadClass(preinh_neu_names[pi]')
                    for tab,entry in [('mem','NPMembraneBioPreinh2_5'),('neu','NSPNeuronGenPreinh2_5')]:
                        values=before.rsplit('const char *preinh_'+tab+'_names[]',1)[1].split('};',1)[0]
                        assert re.findall('"([^"]+)"',values)[3]==entry
                    previous=previous.replace('preinh_mem_names[pi]','"NPMembraneBioPreinh2_5"')
                else:
                    previous=block(before,mark)
                    assert previous==segment
                yield family,name,previous,segment,name!=added


def generate():
    src=source.read_bytes()
    declarations=[]
    fragments=[]
    for family,(_,rev) in families.items():
        declarations.append(header(family,rev))
        fragments.append(f'''{{
 UEPtr<Trial{family}> seed=new Trial{family};
 seed->SetName("Trial{family}");
 seed->Default();
 UploadClass("Trial{family}",seed);
}}''')
    for family,name,parent,segment,exists in specs():
        current='NSPNeuronGen'+('Preinh2_5' if 'Preinh' in name else '')
        params=dict(re.findall(r'n->(\w+)=([0-9.e+-]+);',segment))
        direct=['channel->Capacity='+params['MembraneCapacity']+';',
                'synapse->DissociationTC='+params['SynapseDissociationTC']+';']
        if family=='Asym':
            direct.append('synapse->SecretionTC='+params['SynapseSecretionTC']+';')
            for side in ['Exc','Inh']:
                resistance=params[side+'MembraneResistance']
                direct.append(f'if(side=="{side}"){{channel->Resistance={resistance}; channel->RestingResistance={resistance}; synapse->Resistance={params[side+"SynapseResistance"]};}}')
        def fragment(s,extended):
            cls='Trial'+family if extended else 'NPulseNeuron'
            code=s.replace('NPulseNeuron',cls).replace('"NPNeuron"','"Trial'+family+'"' if extended else '"NPNeuron"')
            return 'UEPtr<'+cls+'> worker;\n'+re.sub(r'\bn\b','worker',code)+'\ncell=worker;'
        body=Path(__file__).with_suffix('.inc').read_text(encoding='ascii')
        body=body.replace('// PARENT',fragment(parent,exists)).replace('// ARCHIVE',fragment(segment,True))
        body=body.replace('// CONFIGURE','\n'.join(direct)).replace('PROFILE',name).replace('MODERN',current)
        fragments.append(body)
    emit=Path(__file__).with_name('asym_study.inc').read_text(encoding='ascii')
    emit=emit.replace('row.name,mode,phase,trial->builds','profile,mode,phase,0u')
    operation='''{
 FILE* dest=std::fopen(".lab/packs/events.csv","w");
 if(!dest)throw 1;
 std::fprintf(dest,"profile,mode,phase,unused,property,value\\n");
 auto record=[&](const char* profile,int mode,UEPtr<NPulseNeuron> trial,const char* phase){
 '''+emit+'\n};\n'+'\n'.join(fragments)+'\nstd::fclose(dest);\n}'
    for point,extra in [(b'NPulseLibrary PulseLibrary;','\n'.join(declarations)),(b'UploadClass("NSPNeuronBio",n);',operation)]:
        assert src.count(point)==1
        src=src.replace(point,point+b'\n'+extra.encode('ascii'))
    base.mkdir(exist_ok=True)
    (base/'NPulseLibrary.cpp').write_bytes(b'#include <cstdio>\n'+src)


def observe(exe,template):
    from native import execute
    exe=exe.resolve()
    folder=base.resolve()/'project'
    folder.mkdir(exist_ok=True)
    for k in ['Interface.xml','project.ini','Model_00.xml','Parameters_00.xml']:
        shutil.copyfile(template/k,folder/k)
    raw=exe.parent/base/'events.csv'
    raw.parent.mkdir(exist_ok=True,parents=True)
    runs=[]
    for i in [1,2]:
        registry=base.resolve()/f'registry-init{i}.tsv'
        env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(registry),NMSDK_EDUCATION_HZ='8000',
                 NMSDK_EDUCATION_CLASS='list')
        target=base/f'events-init{i}.csv'
        if raw.exists() or target.exists():raise FileExistsError(raw)
        execute(exe,folder,[],base/f'console-init{i}.log',env)
        raw.rename(target)
        assert registry.read_bytes().count(b'PackTrial')==68
        runs.append([i,*[hashlib.sha256(p.read_bytes()).hexdigest() for p in (exe,base/'NPulseLibrary.cpp',target)]])
    assert runs[0][1:]==runs[1][1:]
    write('Pack-Runs','trial console_sha256 source_sha256 events_sha256',runs)
    with target.open() as f:
        rows=list(csv.reader(f))
    write('Pack-Registration',' '.join(rows[0]),rows[1:])


if __name__=='__main__':
    if len(sys.argv)==1:generate()
    else:observe(*map(Path,sys.argv[1:]))
