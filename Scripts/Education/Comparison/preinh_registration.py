"""Replay the exact two Preinh registration bodies and a native direct configuration."""
from defaults_study import store,path,git,source,write
from asym_study import props
from pathlib import Path
import csv,hashlib,os,re,sys,shutil

base=Path('.lab/preinh-registration')
name='NSPNeuronGenPreinh2_5D002C25e11'
before='02c89326bd'
after='8c04814f74'


def block(rev):
    text=git(store,'show',rev+':'+path)
    part,mark,_=text.partition('UploadClass("'+name+'"')
    assert mark
    return part[part.rindex('n=dynamic_pointer_cast<NPulseNeuron>'):].strip()


def generate():
    parent=block(before)
    fixed=block(after)
    assert parent.count('n->Build();')==2
    assert re.sub(r'//[^\n]*\n\s*','',fixed).replace('n->ApplyElementDefaults();','n->Build();')==parent
    core=':Core/NPulseNeuron.cpp'
    decl=git(store,'show',after+core)
    assert decl==git(store,'show',before+core)
    methods=[]
    for f in ['SetUseElementDefaults',*('Set'+p for p in props),'ApplyElementDefaults']:
        m=re.search(r'(?:void|bool) NPulseNeuron::'+f+r'\([^)]*\)\s*\{.*?\n\}',decl,re.S)
        methods.append(m[0].replace('NPulseNeuron::',''))
    header=Path(__file__).with_name('defaults_study.inc').read_text(encoding='ascii').split('// FACTORY')[0]
    extra=[p for p in props if p not in ('SynapseDissociationTC','MembraneCapacity')]
    header=header.replace('// METHODS','\n'.join(methods))
    header=header.replace(' unsigned builds',''.join(' UProperty<double,TrialNeuron,ptPubParameter> '+p+'{"'+p+'",this,&TrialNeuron::Set'+p+'};\n' for p in extra)+' unsigned builds')
    header=header.replace('  MembraneCapacity=0.;','  MembraneCapacity=0.;\n'+''.join('  '+p+'=0.;\n' for p in extra))
    body=Path(__file__).with_suffix('.inc').read_text(encoding='ascii')
    emit=Path(__file__).with_name('asym_study.inc').read_text(encoding='ascii')
    emit=emit.replace('row.name,mode,phase,trial->builds','version,mode,phase,builds')
    body=body.replace('// EMIT',emit)
    for label,fragment in [('BEFORE',parent),('AFTER',fixed)]:
        fragment=re.sub(r'//[^\n]*','',fragment).replace('NPulseNeuron','TrialNeuron').replace('"NPNeuron"','"TrialDefaults"')
        fragment=fragment.replace('n->UseElementDefaults=true;', 'record(n,"first");\n  n->UseElementDefaults=true;')
        body=body.replace('// '+label,re.sub(r'\bn\b','replayCell',fragment))
    src=source.read_bytes()
    marker=b'UploadClass(preinh_neu_names[pi], n);'
    assert marker in src
    for point,extra in [(b'NPulseLibrary PulseLibrary;',header),(b'UploadClass("NSPNeuronBio",n);',body)]:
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
        assert registry.read_bytes().count(b'TrialFastPreinh')==4
        runs.append([i,*[hashlib.sha256(p.read_bytes()).hexdigest() for p in (exe,base/'NPulseLibrary.cpp',target)]])
    assert runs[0][1:]==runs[1][1:]
    write('Preinh-Runs','trial console_sha256 source_sha256 events_sha256',runs)
    with target.open() as f:
        rows=list(csv.reader(f))
    write('Preinh-Registration',' '.join(rows[0]),rows[1:])


if __name__=='__main__':
    if len(sys.argv)==1:generate()
    else:observe(*map(Path,sys.argv[1:]))
