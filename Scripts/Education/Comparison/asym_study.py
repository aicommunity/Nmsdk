"""AsymRm history and isolated registration test. Run from Nmsdk root."""
from defaults_study import store,path,git,blobs,objects,read,write,source
from pathlib import Path
import csv,hashlib,os,re,sys,shutil

base=Path('.lab/asym-cells')
props='SynapseDissociationTC SynapseSecretionTC MembraneCapacity ExcMembraneResistance InhMembraneResistance ExcSynapseResistance InhSynapseResistance'.split()
def inventory():
    revisions=[line.split() for line in git(store,'log','--all','--full-history','--format=%H %cI','--',path).splitlines()]
    refs=objects(store,[c+':'+path for c,d in revisions])
    versions=blobs(store,list({v.split()[0] for v in refs.values() if v.endswith(' blob')}))
    profiles={}
    log=[]
    for commit,date in sorted(revisions,key=lambda r:r[1]):
        blob=refs[commit+':'+path].split()[0]
        text=b'\n'.join(versions.get(blob,[])).decode('ascii','replace')
        for m in re.finditer(r'UploadClass\("([^"]*AsymRm[^"]*)",\s*n\);',text):
            block=text[:m.start()].rsplit('TakeObject("NPNeuron")',1)[1]
            assert 'SynapseTypicalPulseDuration' not in block
            settings=dict(re.findall(r'n->(\w+)\s*=\s*([^;]+);',block))
            assert settings['LTMembraneClassName']=='""' and settings['LTZoneClassName']=='"NPulseLTZoneThreshold"'
            assert block.index('n->Build();')<block.index('n->UseElementDefaults=true;')<block.index('n->ApplyElementDefaults();')
            assert block.count('n->LTZone->Threshold=0.0117;')==2
            row=[settings['MembraneClassName'].strip('"')]+[settings[p] for p in props]
            assert profiles.setdefault(m[1],row)==row
            log.append([commit,date,blob,m[1],*row])
        assert text.count('UploadClass("NSPNeuronGenAsymRm')+text.count('UploadClass("NSPNeuronGenPreinh2_5AsymRm')==sum(1 for r in log if r[0]==commit)
    assert len(profiles)==9
    write('Asym-Registrations','sha committed blob class membrane '+' '.join(props),log)
    print(len(revisions),len(versions)-1,len(log),len({r[2] for r in log}))
    return profiles

def generate():
    profiles=inventory()
    decl=git(store,'show','780ffc7fee:Core/NPulseNeuron.cpp')
    methods=[]
    for name in ['SetUseElementDefaults',*('Set'+p for p in props),'ApplyElementDefaults']:
        m=re.search(r'(?:void|bool) NPulseNeuron::'+name+r'\([^)]*\)\s*\{.*?\n\}',decl,re.S)
        methods.append(m[0].replace('NPulseNeuron::',''))
    rows='struct Row { const char *name,*membrane; double '+','.join(props)+'; } kFast[]={\n'
    for name,(membrane,*values) in profiles.items():
        rows+='{"'+name+'","'+membrane+'",'+','.join(values)+'},\n'
    rows+='};'
    template=Path(__file__).with_name('defaults_study.inc').read_text(encoding='ascii')
    header,body=template.split('// FACTORY')
    header=header.replace('// METHODS','\n'.join(methods))
    extra=[p for p in props if p not in ('SynapseDissociationTC','MembraneCapacity')]
    header=header.replace(' unsigned builds',''.join(' UProperty<double,TrialNeuron,ptPubParameter> '+p+'{"'+p+'",this,&TrialNeuron::Set'+p+'};\n' for p in extra)+' unsigned builds')
    header=header.replace('  MembraneCapacity=0.;','  MembraneCapacity=0.;\n'+''.join('  '+p+'=0.;\n' for p in extra))
    body=body.replace('fast-cells','asym-cells').replace('"NPMembraneBio"', 'row.membrane').replace('// TABLE',rows)
    body=body.replace('enabled,parent_capacity_F,parent_dissociation_s,membrane,child,applied','property,value')
    body=body[:body.index('   for(auto m:trial')] + Path(__file__).with_suffix('.inc').read_text(encoding='ascii') + body[body.index('  };\n  auto configure'):]
    body=body.replace('   trial->SynapseDissociationTC=row.dissoc;\n   trial->MembraneCapacity=row.cap;', '\n'.join('   trial->'+p+'=row.'+p+';' for p in props))
    src=source.read_bytes()
    for point,extra in [(b'NPulseLibrary PulseLibrary;',header),(b'UploadClass("NSPNeuronGen",n);',body)]:
        assert src.count(point)==1
        src=src.replace(point,point+b'\n'+extra.encode('ascii'))
    base.mkdir(exist_ok=True)
    (base/'NPulseLibrary.cpp').write_bytes(b'#include <cstdio>\n'+src)

if __name__=='__main__' and len(sys.argv)==1:generate()

def observe(exe,template):
    from native import execute
    exe=exe.resolve()
    folder=base.resolve()/'project'
    folder.mkdir(exist_ok=True)
    for k in ['Interface.xml','project.ini','Model_00.xml','Parameters_00.xml']:
        shutil.copyfile(template/k,folder/k)
    raw=exe.parent/base/'events.csv'
    raw.parent.mkdir(exist_ok=True,parents=True)
    for i in [1,2]:
        registry=base.resolve()/f'registry{i}.tsv'
        env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(registry),NMSDK_EDUCATION_HZ='8000',
                 NMSDK_EDUCATION_CLASS='list')
        target=base/f'events{i}.csv'
        if raw.exists() or target.exists():raise FileExistsError(target)
        execute(exe,folder,[],base/f'console{i}.log',env)
        raw.rename(target)
        assert registry.read_bytes().count(b'TrialNSPNeuronGen')==36
    assert (base/'events1.csv').read_bytes()==(base/'events2.csv').read_bytes()
    print(hashlib.sha256(exe.read_bytes()).hexdigest(),hashlib.sha256(target.read_bytes()).hexdigest())

if __name__=='__main__' and len(sys.argv)==3:observe(*map(Path,sys.argv[1:]))

def history():
    commits=sorted({r['sha'] for r in read('Asym-Registrations')})
    rows=[]
    for cls,names in [('NPulseNeuron',['ApplyElementDefaults','SetUseElementDefaults',*('Set'+p for p in props)]),
                      ('NPulseSynapse',['SetDissociationTC','SetSecretionTC','SetResistance'])]:
        refs=objects(store,[c+':Core/'+cls+'.cpp' for c in commits])
        files=blobs(store,[v.split()[0] for v in refs.values()])
        for name in names:
            unique=set()
            for locator,ref in sorted(refs.items()):
                blob=ref.split()[0]
                text=b'\n'.join(files[blob])
                fn=re.search(rb'(?:void|bool) '+cls.encode()+b'::'+name.encode()+rb'\([^)]*\)\s*\{.*?\n\}',text,re.S)[0]
                late=b'SynapseTypicalPulseDuration' in fn
                if late:
                    assert b'SynapseTypicalPulseDuration = 0.0;' in text
                    assert fn.count(b'syn->TypicalPulseDuration = tpd;')==2
                    normalized=fn.replace(b'\n const double tpd = SynapseTypicalPulseDuration.GetData();',b'')
                    normalized=normalized.replace(b' && tpd <= 0.0',b'').replace(b' || tpd > 0.0',b'')
                    normalized=normalized.replace(b'\n     if(tpd > 0.0)\n      syn->TypicalPulseDuration = tpd;',b'')
                else: normalized=fn
                unique.add(normalized)
                rows.append([locator.split(':')[0],cls,name,blob,hashlib.sha256(fn).hexdigest(),int(late)])
            assert len(unique)==1,name
    write('Asym-Methods','commit component method file_blob method_sha256 conditional_pulse_duration',rows)

def evaluate():
    profiles=inventory()
    history()
    raw=base/'events1.csv'
    assert raw.read_bytes()==(base/'events2.csv').read_bytes()
    with raw.open() as f:records=list(csv.DictReader(f))
    groups={}
    builds={}
    for r in records:
        key=r['name'],int(r['variant']),r['phase']
        fields=groups.setdefault(key,{})
        assert r['property'] not in fields
        fields[r['property']]=float(r['value'])
        assert builds.setdefault(key,int(r['builds']))==int(r['builds'])
    assert len(groups)==len(profiles)*16
    summary=[]
    laws=[]
    for name,(membrane,*values) in profiles.items():
        p=dict(zip(props,map(float,values),strict=True))
        expected={'LTZone.Threshold':.0117}
        inhibition=membrane=='NPMembraneBioPreinh2_5'
        for side in ['Exc','Inh']:
            rm=p[side+'MembraneResistance']
            rs=p[side+'SynapseResistance']
            cm=p['MembraneCapacity']
            for child,settings in [('Channel',dict(Capacity=cm,Resistance=rm,RestingResistance=rm,FBResistance=1e7)),
                ('Synapse1',dict(SecretionTC=p['SynapseSecretionTC'],DissociationTC=p['SynapseDissociationTC'],
                                 Resistance=rs,UsePresynapticInhibition=float(inhibition),InhibitionCoeff=2.5 if inhibition else 0.))]:
                for field,value in settings.items():expected['Soma1.'+side+child+'.'+field]=value
            laws.append([name,side,cm,rm,rs,rm*cm,rs/rm,rs/(rs+rm),rm*cm/(1+rm/rs)**2,rs/(rs+1e7)])
        baseline=groups[name,0,'first']
        for mode in range(4):
            for phase in ('first','prototype','taken','instance'):
                key=name,mode,phase
                got=groups[key]
                assert got.keys()==expected.keys()
                assert got==(expected if mode==3 or (mode==2 and phase!='first') else baseline)
                diff=[k for k in expected if got[k]!=expected[k]]
                summary.append([*key,builds[key],len(got),len(diff),' '.join(diff)])
            assert builds[name,mode,'first']==builds[name,mode,'prototype']
    write('Asym-Children',' '.join(records[0]),[list(r.values()) for r in records])
    write('Asym-Instances','class variant phase builds properties mismatches differing_fields',summary)
    write('Asym-Channel','class channel C_F Rm_ohm Rs_ohm tau_0_s ratio remaining tau_loaded_s remaining_at_FBResistance',laws)
    print(len(records),len(summary),len(laws))

if __name__=='__main__' and sys.argv[1:]==['report']:evaluate()

def response(exe,directory):
    import numpy as np
    import subprocess
    directory.mkdir()
    tests=[]
    for row in read('Asym-Channel')+[dict.fromkeys(['class','channel'],'CSNM2022')|dict(C_F=1e-9,Rm_ohm=1e7,Rs_ohm=2e7)]:
        c,r,rs=map(float,(row['C_F'],row['Rm_ohm'],row['Rs_ohm']))
        b=1+r/rs
        tau=r*c/b**2
        hz=16000
        while True:
            tests.append((row['class'],row['channel'],hz,c,r,rs,tau,round(24*tau*hz)))
            if tau*hz>=512:break
            hz*=2
    with (directory/'input.txt').open('w') as stream:
        for i,(_,_,hz,c,r,rs,tau,n) in enumerate(tests,1):
            print(i,rs/r,1,r,c,-1,hz,n,file=stream)
    for k in (1,2):
        subprocess.run([exe.resolve(),'input.txt',f'applied{k}.csv',f'trace{k}.bin'],cwd=directory,check=True)
    for ext in ['trace{}.bin','applied{}.csv']:
        hashes=[]
        for k in (1,2):
            with (directory/ext.format(k)).open('rb') as f:hashes.append(hashlib.file_digest(f,'sha256').hexdigest())
        assert len(set(hashes))==1
        print(ext,hashes[0])
    data=np.memmap(directory/'trace1.bin',mode='r',dtype='<f8').reshape(-1,5)
    with (directory/'applied1.csv').open() as f:applied=list(csv.DictReader(f))
    rows=[]
    pos=0
    for i,((name,channel,hz,c,r,rs,tau,n),a) in enumerate(zip(tests,applied,strict=True),1):
        np.testing.assert_allclose([float(a[p]) for p in ['id','Hz','steps','G_S','Rm','Cm','drive']],
                                   [i,hz,n,1/rs,r,c,-1],rtol=1e-13,atol=0.)
        x=-data[pos:pos+n,0]
        pos+=n
        z=rs/(r+rs)
        t=np.arange(1,n+1)/hz
        exact=-z*np.expm1(-t/tau)
        discrete=z*(1-(1-1/(hz*tau))**np.arange(1,n+1))
        err=np.max(abs(x-exact))
        residual=np.max(abs(x-discrete))
        assert residual<1e-12
        if tau*hz>=512:assert err<.0005
        rows.append([name,channel,hz,n,tau,1/(hz*tau),z,x[-1],abs(x[-1]-z),err,residual,err<=.0005])
    assert pos==len(data)
    write('Asym-Response','class channel Hz steps tau_s step_ratio target final end_error max_error discrete_error pass',rows)
    print(len(rows),pos)

if __name__=='__main__' and sys.argv[1:2]==['response']:
    response(*map(Path,sys.argv[2:]))
