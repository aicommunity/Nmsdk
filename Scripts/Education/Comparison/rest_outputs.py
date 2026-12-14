"""Reset a real two-neuron C++ project repeatedly, observing state before any Calculate."""
from pulse_events import Path,sys,read,save,setp,exe,execute,hashlib,table,csv,os
from history import write
import subprocess,re,shutil

sdk=Path('Libraries/Nmsdk-PulseLib')
lab=Path('.lab/restStudy')
samples=Path('Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/CSNMMethods')
base='0d5f11094d155268f878f874291c0f004219e93f'
current='8895a5ace0c94adbc075bb48f5a755ae1409ebd4'
parallel='9d8bac51ca526ea5d3bd27d6646c9260c5f1e55a'
profiles=['Base','Parallel','Current','Clear','Publish']

def sha(raw):return hashlib.sha256(raw).hexdigest()

def prepare():
    rows=[]
    for name in ['NConstGenerator','NPulseSynapseCommon','NPulseSynapse']:
        def fetch(rev):
            store=Path('.lab/history/Nmsdk-PulseLib.git') if rev==parallel else sdk
            return subprocess.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(store),'show',rev+':Core/'+name+'.cpp'])
        def reset(raw):
            return re.search(rb'bool '+name.encode()+rb'::AReset\(void\)\s*\{.*?^\}',raw,re.S|re.M).group()
        now=fetch(current)
        alt=fetch(parallel)
        variants=dict(Base=now.replace(reset(now),reset(fetch(base))),Current=now,Parallel=now.replace(reset(now),reset(alt)))
        if name=='NConstGenerator':
            for key,expression in [('Publish',b'Amplitude.GetData()'),('Clear',b'0.')]:
                impl=(b'bool NConstGenerator::AReset(void)\n{\n if(!NSource::AReset()) return false;\n'
                      b' Output.Assign(1,1,'+expression+b');\n UpdateOutputFlag=true;\n return true;\n}')
                variants[key]=now.replace(reset(now),impl)
        elif name=='NPulseSynapseCommon':
            impl=now.replace(b' PreOutput=0;\n InputPulseSignal=false;',b' PreOutput=0;\n Output.ToZero();\n InputPulseSignal=false;')
            assert reset(impl)!=reset(now)
            variants.update(Clear=impl,Publish=impl)
        else:
            assert reset(alt)==reset(now) or b'VSecretionTC=SecretionTC*TimeStep;' in reset(alt)
            variants.update(Clear=now,Publish=now)
        for key in profiles:
            dst=lab/key/'reset'/(name+'.cpp')
            dst.parent.mkdir(exist_ok=True,parents=True)
            data=variants[key]
            if dst.exists():assert dst.read_bytes()==data
            else:dst.write_bytes(data)
            rows.append([key,name,current,parallel if key=='Parallel' else base if key=='Base' else '',sha(data),sha(reset(data))])
    write('Reset-Sources','profile component source reset_override file_sha256 reset_sha256',rows)

def project(d,hz,case):
    d.mkdir(exist_ok=False,parents=True)
    for file in ('Model_00.xml','Parameters_00.xml','Interface.xml','project.ini'):
        shutil.copyfile(samples/file,d/file)
    ini=d/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'TimeStep>8000<',f'TimeStep>{hz}<'.encode()))
    for file in ('Model_00.xml','Parameters_00.xml'):
        m=read(d/file)
        comp=m.find('Model/Components')
        setp(comp.find('PGenerator'),Delay=0.,PulseLength=.001)
        for cell in ['Sequential','Midpoint']:
            parts=comp.find(cell+'/Components')
            if case=='asymmetric':
                setp(parts.find('PosGenerator'),Amplitude=.85)
                setp(parts.find('NegGenerator'),Amplitude=-.8)
            if case=='source-first':
                for source in ['NegGenerator','PosGenerator']:
                    obj=parts.find(source)
                    parts.remove(obj)
                    parts.insert(0,obj)
        save(d/file,m)

def run(dest,version):
    for case in ['original','source-first','asymmetric']:
        for hz in [2000,8000,32000]:
            d=dest/version/(case+str(hz))
            project(d,hz,case)
            env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(d/'states.tsv'),
                     NMSDK_EDUCATION_HZ=str(hz),NMSDK_EDUCATION_REST='1')
            execute(exe,d,[],d/'console.log',env)
            (d/'sha').write_text(sha(exe.read_bytes()))
            print(version,case,hz,flush=True)

def report(dest):
    import gzip,io,math
    from history import out
    results=[];archive=[]
    for case in ['original','source-first','asymmetric']:
        for hz in [2000,8000,32000]:
            data={}
            for version in profiles+['Final']:
                d=dest/version/(case+str(hz))
                with (d/'states.tsv').open() as stream:rows=list(csv.DictReader(stream,delimiter='\t'))
                sets=[{(int(r['tick']),r['component'],r['key']):float(r['value'])
                       for r in rows if int(r['run'])==trial} for trial in range(3)]
                cold,second,third=sets
                assert len(cold)==28*(1+hz//200) and len(rows)==len(cold)*3
                assert cold.keys()==second.keys()==third.keys()
                assert all(math.isfinite(x) for trial in sets for x in trial.values())
                data[version]=sets
                for r in rows:
                    archive.append([version,case,hz,*r.values()])
            assert data['Clear']==data['Final'] and data['Parallel']==data['Publish']
            assert data['Final'][0]==data['Current'][0]
            for version,trials in data.items():
                for neuron in ['Sequential','Midpoint']:
                    init,second,third=trials
                    prefix=neuron+'.'
                    selected=[p for p in init if p[1].startswith(prefix)]
                    def differences(x,y):return sum(x[p]!=y[p] for p in selected)
                    key=(0,prefix+'Dendrite1_1.ExcSynapse1','Output')
                    drive=(0,prefix+'PosGenerator','Output')
                    potential=(1,prefix+'LTZone','OutputPotential')
                    assert second[(key[0],key[1],'PreOutput')]==0.
                    diff=differences(init,second)
                    if version in ('Final','Clear','Publish','Parallel'):
                        assert not diff and not differences(second,third) and second[key]==0.
                    results.append([version,case,hz,neuron,len(selected),diff,differences(second,third),
                                    differences(init,data['Current'][0]),init[key],second[key],init[drive],
                                    second[drive],init[potential],second[potential],
                                    (dest/version/(case+str(hz))/'sha').read_text()])
    write('Reset-Outputs','version case Hz neuron observations first_vs_second second_vs_third cold_vs_current conductance_start conductance_restart source_start source_restart potential_first_tick_au potential_repeated_tick_au console_sha256',results)
    with (out/'Reset-States.csv.gz').open('wb') as file,gzip.GzipFile(filename='',fileobj=file,mode='wb',mtime=0) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow('version case Hz trial tick node property value'.split())
        writer.writerows(archive)
    print(len(results),len(archive))
    for k in data:
        rows=[r for r in results if r[0]==k]
        print(k,sum(r[5]>0 for r in rows),sum(r[6]>0 for r in rows),sum(r[7]>0 for r in rows))

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='report':report(Path(sys.argv[2]))
    else:run(Path(sys.argv[1]).resolve(),sys.argv[2])
