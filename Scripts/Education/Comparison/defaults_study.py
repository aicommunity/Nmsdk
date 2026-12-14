"""Study kFast registrations in isolated copies, without adding classes to the product."""
from parallel_parents import git,lab,out,write,objects,blobs,read
from pathlib import Path
import re,csv,sys

store=lab/'Nmsdk-PulseLib.git'
path='Core/NPulseLibrary.cpp'
base=Path('.lab/fast-cells')
source=Path('Libraries/Nmsdk-PulseLib')/path
prefix='f50c5341b9'
def inventory():
    hist=git(store,'log','--all','--full-history','--format=%H %cI','--',path)
    commits=[s.split() for s in hist.splitlines()]
    refs=objects(store,[c+':'+path for c,d in commits])
    contents=blobs(store,[v.split()[0] for v in refs.values() if v.endswith(' blob')])
    summary=[];entries=[];versions=set()
    for c,date in sorted(commits,key=lambda p:p[1]):
        blob=refs[c+':'+path]
        if blob.endswith(' missing'):
            summary.append([c,date,'absent',0,0,'',''])
            continue
        key=blob.split()[0]
        src=b'\n'.join(contents[key]).decode('ascii','replace')
        fast=re.findall(r'\{"(NSPNeuronGenD(\d+)C(\d+)e(\d+))",\s*([\d.e+-]+),\s*([\d.e+-]+)\}',src)
        block=src.partition('FastCell kFast[]')[2].partition('UploadClass(kFast')[0]
        assert bool(fast)==bool(block) and (len(fast)==8 or not fast)
        other=src.partition('UploadClass("NSPNeuronGenPreinh2_5D002C25e11"')
        method='direct' if other[1] and 'ApplyElementDefaults(' in other[0].rsplit('TakeObject("NPNeuron")',1)[-1] else ('build' if other[1] else '')
        diff=0
        for name,tc,mant,exp,tau,cap in fast:
            inferred=float(mant+'e-'+exp)
            assert int(tc)*.001==float(tau)
            diff+=inferred!=float(cap)
            if key not in versions:
                entries.append([key,name,tau,cap,inferred,int(inferred!=float(cap))])
        versions.add(key)
        summary.append([c,date,key,len(fast),diff,block.count('n->Build();'),method])
    write('Fast-Registrations','sha committed blob rows different_from_name build_calls preinh2_5',summary)
    write('Fast-Defaults','blob class dissociation_s declared_capacity_F inferred_from_name_F mismatch',entries)
    print(len(commits),len(versions),len(entries),sum(bool(row[3]) for row in summary))
    assert b'D005C25e11' not in source.read_bytes()

def generate():
    inventory()
    decl=git(store,'show',prefix+':Core/NPulseNeuron.cpp')
    ref=git(store,'show',prefix+':'+path)
    methods=[]
    for name in ['SetUseElementDefaults','SetMembraneCapacity','SetSynapseDissociationTC','ApplyElementDefaults']:
        m=re.search(r'(?:void|bool) NPulseNeuron::'+name+r'\([^)]*\)\s*\{.*?\n\}',decl,re.S)
        methods.append(m[0].replace('NPulseNeuron::',''))
    rows=ref[ref.index('struct FastCell'):ref.index('const int fast_n')]
    h=(Path(__file__).parent/'defaults_study.inc').read_text(encoding='ascii')
    header,body=h.replace('// METHODS','\n'.join(methods)).replace('// TABLE',rows).split('// FACTORY')
    src=source.read_bytes()
    for point,extra in [(b'NPulseLibrary PulseLibrary;',header),(b'UploadClass("NSPNeuronGen",n);',body)]:
        assert src.count(point)==1
        src=src.replace(point,point+b'\n'+extra.encode('ascii'))
    base.mkdir(exist_ok=True)
    (base/'NPulseLibrary.cpp').write_bytes(b'#include <cstdio>\n'+src)

def observe(exe,template):
    from native import execute
    import shutil,os,hashlib
    exe=exe.resolve()
    folder=base.resolve()/'project'
    folder.mkdir(exist_ok=True)
    for k in ['Interface.xml','project.ini','Model_00.xml','Parameters_00.xml']:
        shutil.copyfile(template/k,folder/k)
    raw=exe.parent/base/'events.csv'
    raw.parent.mkdir(exist_ok=True,parents=True)
    previous=None
    for i in [1,2]:
        registry=base.resolve()/f'registry{i}.tsv'
        env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(registry),NMSDK_EDUCATION_HZ='8000',
                 NMSDK_EDUCATION_CLASS='list')
        if raw.exists():raise FileExistsError(raw)
        execute(exe,folder,[],base/f'console{i}.log',env)
        rows=raw.read_bytes()
        assert registry.read_bytes().count(b'TrialNSPNeuronGenD')==32
        if previous is not None:assert rows==previous
        previous=rows
        raw.rename(base/f'events{i}.csv')
    print(hashlib.sha256(exe.read_bytes()).hexdigest(),hashlib.sha256(previous).hexdigest())

def evaluate():
    with (base/'events1.csv').open(newline='') as stream:rows=list(csv.DictReader(stream))
    assert (base/'events1.csv').read_bytes()==(base/'events2.csv').read_bytes()
    declared={r['class']:r for r in read('Fast-Defaults')}
    groups={}
    for r in rows:
        key=r['name'],int(r['variant']),r['phase']
        group=groups.setdefault(key,{})
        child=r['membrane']+'.'+r['child']
        assert child not in group
        group[child]=r
    checks=[]
    for (name,mode,phase),items in groups.items():
        expected=declared[name]
        same=changed=0
        for child,r in items.items():
            field='declared_capacity_F' if 'Channel' in child else 'dissociation_s'
            same+=float(r['applied'])==float(expected[field])
            original=groups[name,0,phase][child]
            changed+=r['applied']!=original['applied']
        checks.append([name,mode,phase,r['builds'],r['enabled'],r['parent_capacity_F'],
                       r['parent_dissociation_s'],len(items),same,changed])
    assert len({(n,m) for n,m,p in groups if p=='instance'})==32
    assert len(rows)==512 and len(groups)==128
    for name in declared:
        for phase in ('first','prototype','taken','instance'):
            baseline=groups[name,0,phase]
            assert set(baseline)=={'Soma1.'+s for s in ['ExcChannel','InhChannel','ExcSynapse1','InhSynapse1']}
            for i in range(4):
                configured=i==3 or (i>0 and phase!='first')
                applied=i==3 or (i==2 and phase!='first')
                for child,r in groups[name,i,phase].items():
                    assert int(r['enabled'])==int(configured)
                    assert r['builds']==groups[name,i,'first'][child]['builds']
                    prop='declared_capacity_F' if 'Channel' in child else 'dissociation_s'
                    default=1e-9 if 'Channel' in child else .005
                    assert float(r['applied'])==(float(declared[name][prop]) if applied else default)
                    for key,label in [('parent_capacity_F','declared_capacity_F'),('parent_dissociation_s','dissociation_s')]:
                        assert float(r[key])==(float(declared[name][label]) if configured else 0.)
    write('Fast-Children',' '.join(rows[0]),[list(r.values()) for r in rows])
    write('Fast-Instances','name variant phase builds enabled parent_capacity_F parent_dissociation_s children matching_table changed_from_base',checks)
    print(len(rows),len(groups))
    for row in checks[:16]:print(*row)

if __name__=='__main__':
    if len(sys.argv)==1:generate()
    else:
        if len(sys.argv)==3:observe(*map(Path,sys.argv[1:]))
        evaluate()
