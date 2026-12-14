"""Assemble historical method bodies without editing their calculations."""
from pathlib import Path
import subprocess as sp
import sys,hashlib,csv,re,io,os
import numpy as np
from neu12_bin_replay import cells,revs,prepare,capture,read,save,setp,src
out=src/'Historical'

def table(name,head,rows):
    out.mkdir(exist_ok=True,parents=True)
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([head.split(),*rows])

def extract(base):
    def git(*args):
        return sp.check_output(['git','-C',repo,'--no-lazy-fetch',*args])
    base.mkdir(parents=True)
    adapter=Path(__file__).with_suffix('.cpp')
    items=re.findall(r'#include "(\w+)_(\w+)\.inc"',adapter.read_text())
    rows=[]
    for name,m in items:
        path='Core/'+name+'.cpp'
        generator=name=='NPulseGenerator'
        repo='.lab/history/'+('Nmsdk.git' if generator else 'Nmsdk-PulseLib.git')
        revisions=['46ae425e18a'] if generator else ['8a8a5208','e64a437c']
        blobs=[git('rev-parse',r+':'+path).decode().strip() for r in revisions]
        bodies=[]
        for blob in blobs:
            b=git('cat-file','blob',blob)
            i=b.index(b'{',b.index(('::'+m+'(').encode()))
            bodies.append(b[i:b.index(b'\n}',i)+2])
        assert len(set(bodies))==1
        f=base/(name+'_'+m+'.inc')
        f.write_bytes(bodies[0])
        rows.append([repo,path,m,blobs[0],blobs[1] if not generator else "",hashlib.sha256(bodies[0]).hexdigest()])
    table('Sources','repo file method november_blob december_blob method_sha256',rows)
    sp.run(['cl','/nologo','/EHsc','/std:c++17','/O2','/fp:precise','/source-charset:.1251','/I.',str(adapter.resolve())],cwd=base,check=True)

def configure(d,rev,zero,stabilizer,legacy=False):
    prepare(d,rev,'Modern',True)
    for name in ['Model_00.xml','Parameters_00.xml']:
        t=read(d/name)
        if legacy:setp(t.find('Model/Components/PGenerator'),UseLegacyPulsePause=True)
        for tag in ['ExcChannel','InhChannel']:
            for ch in t.iter(tag):
                if zero:setp(ch,ZeroInitialPotential=True)
        for zone in t.iter('LTZone'):
            if not stabilizer:setp(zone,UseSpikeStabilizer=False)
        save(d/name,t)

def validate_project(rev):
    from neu12_bin_replay import git,xml
    for name in ['model.xml','Parameters.xml']:
        comp=xml.fromstring(git(rev,name)).find('Model/Components')
        def check(n,**props):
            for k,v in props.items():
                assert float(n.findtext('Parameters/'+k))==v,(rev,n.tag,k)
        check(comp.find('PGenerator'),Frequency=1,Amplitude=1,FrequencyDeviation=0,PulseLength=.001)
        for cell in cells:
            nodes=comp.find(cell+'/Components')
            assert [x.tag for x in nodes][:4]==['LTZone','PNeuronPosCGenerator','PNeuronNegCGenerator','LTMembrane']
            check(nodes.find('LTZone'),Threshold=1e-5,TimeConstant=.005,PulseAmplitude=1)
            check(nodes.find('PNeuronPosCGenerator'),Amplitude=1)
            check(nodes.find('PNeuronNegCGenerator'),Amplitude=-1)
            assert len(nodes)==(7 if cell.startswith('Moto') else 5)
            for section in nodes[3:]:
                is_lt=section.tag=='LTMembrane'
                check(section,FeedbackGain=2)
                for tag,sign in [('PosChannel',-1),('NegChannel',1)]:
                    check(section.find('Components/'+tag),Type=sign,Resistance=1e7,FBResistance=1e8,
                          Capacity=1e-7 if is_lt or cell.endswith('2') else 1e-9,
                          SecretionTC=.001,DissociationTC=.01,SynapseResistance=1e8,
                          PulseAmplitude=1,InhibitionCoeff=0)

def compare(base,exe):
    import shutil
    rows=[];runs=[];controls=[]
    adapter=base/'bin2012_core.exe'
    previous=src/'Replay/Repeat.csv'
    with previous.open(encoding='utf-8-sig') as f:
        baseline={r['rev']:r['sha256'] for r in csv.DictReader(f) if r['mode']=='Modern'}
    generator=np.loadtxt(io.BytesIO(sp.check_output([str(adapter),'generator'])))
    assert np.array_equal(np.flatnonzero(generator),[0,1,2002,2003])
    for rev in revs:
        validate_project(rev)
        for zero,stab,legacy in [(False,True,False),(False,False,False),(True,True,False),(True,False,False),(True,False,True)]:
            label=('zero' if zero else 'signed')+('_clamp' if stab else '_free')
            if legacy:label='original'
            folder=base/rev/label
            for i in range(1,6 if zero and not stab else 3):
                d=folder/str(i)
                if i<3:configure(d,rev,zero,stab,legacy)
                else:
                    d.mkdir()
                    for name in ['Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
                        shutil.copyfile(folder/str(i-1)/name,d/name)
                a=capture(exe,d,4000,in_memory=True)
                assert not (d/'console.log').read_bytes().strip()
                h=hashlib.sha256()
                for key in sorted(a):h.update(key.encode()+b'\0'+a[key].astype('<f8').tobytes())
                if not zero and stab:assert h.hexdigest()==baseline[rev]
                if i==1:first=h.hexdigest()
                assert h.hexdigest()==first
                for file in ['Model_00.xml','Parameters_00.xml']:
                    t=read(d/file)
                    assert t.findtext("Model/Components/PGenerator/Parameters/UseLegacyPulsePause")==str(int(legacy))
                    flags=[x.text for x in t.iter('ZeroInitialPotential')]
                    assert flags==[str(int(zero))]*24,flags
                    assert [e.text for e in t.iter('UseSpikeStabilizer')]==[str(int(stab))]*4
                    assert all(float(z.findtext('Parameters/TimeConstant'))==.005 for z in t.iter('LTZone'))
                runs.append([rev,label,i,first])
                if i>1:continue
                pulse=a['PGenerator.Output'].ravel()
                if legacy:assert np.array_equal(pulse,generator)
                else:assert np.array_equal(np.flatnonzero(pulse),[0,1,2000,2001])
                inp=''.join(f'{v}\n' for v in pulse).encode()
                for c in cells:
                    size=3 if c.startswith('Moto') else 1
                    cap='1e-7' if c.endswith('2') else '1e-9'
                    def old(signed,port,early):
                        cmd=[str(adapter),str(size),cap,str(int(signed)),str(port),str(early)]
                        raw=sp.check_output(cmd,input=inp)
                        z=np.loadtxt(io.BytesIO(raw))
                        assert z.shape==(4000,11) and np.isfinite(z).all()
                        return z
                    port=2 if c=='SPNeuron2' else 1
                    z=old(not zero,port,0)
                    assert np.array_equal(z,old(not zero,port,0))
                    if port==2:assert np.array_equal(z,old(not zero,1,0))
                    if not stab:
                        early=old(not zero,port,1)
                        controls.append([rev,label,c,int(np.sum(early[:,8]!=z[:,8])),np.max(abs(early[:,7]-z[:,7]))])
                        np.savez_compressed(folder/(c+'.npz'),historical=z,early=early)
                    def times(x):return ' '.join(map(str,np.flatnonzero(np.diff((x>.5).astype(int),prepend=0)>0)))
                    for key,col in [('PNeuronMembrane.ExcChannel.Output',3),('LTZone.OutputPotential',7),('LTZone.Output',8)]:
                        v=a[c+'.'+key].ravel()
                        diff=np.abs(v-z[:,col])
                        where=np.flatnonzero(diff)
                        rows.append([rev,label,c,key,diff.max(),float(np.sqrt(np.mean(diff**2))),
                                     int(where[0]) if len(where) else '',times(z[:,8]),times(a[c+'.LTZone.Output'].ravel())])
                        if not stab:assert not len(where),rows[-1]
            print(rev,label,flush=True)
            table('Compare','rev mode cell signal max_abs rms first_difference historical_ticks native_ticks',rows)
            table('Repeat','rev mode run digest',runs)
            table('Order','rev mode cell changed_output_samples max_potential_difference',controls)
    print(len(rows),len(runs),len(controls))

if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    extract(base)
    compare(base,Path(os.environ['NM_CONSOLE']).resolve())
