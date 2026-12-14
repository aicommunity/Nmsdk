"""Quantify changes between matched native configurations and archive the full series."""
import zipfile,sys,csv,hashlib
from bin2012_core import revs,cells,out,table,np,Path

def trace(d):
    p=d/'1/trace.tsv'
    with p.open() as f:
        keys=f.readline().split()
        a=np.loadtxt(f)
    assert a.shape==(4000,len(keys)) and len(set(keys))==len(keys)==19
    return dict(zip(keys,a.T))

def events(y):
    return ' '.join(map(str,np.flatnonzero(np.diff((y>.5).astype(int),prepend=0)>0)))

def main(base,native):
    pairs=[('signed_clamp','signed_free'),('zero_clamp','zero_free'),
           ('signed_clamp','zero_clamp'),('signed_free','zero_free'),('zero_free','original')]
    rows=[]
    for rev in revs:
        signals={key:trace(base/rev/key) for key in sorted({k for p in pairs for k in p})}
        for left,right in pairs:
            a,b=signals[left],signals[right]
            for cell in cells:
                v=cell+'.LTZone.OutputPotential'
                y=cell+'.LTZone.Output'
                delta=abs(a[v]-b[v])
                changes=np.flatnonzero(delta)
                rows.append([rev,cell,left,right,events(a['PGenerator.Output']),events(b['PGenerator.Output']),
                             events(a[y]),events(b[y]),int(changes[0]) if len(changes) else '',
                             delta.max(),np.sqrt(np.mean(delta**2)),int(np.sum(a[y]!=b[y]))])
    table('Factors','rev cell left right input_left input_right output_left output_right first_change_tick max_abs_au rms_au different_level_ticks',rows)
    with (out/'Compare.csv').open(encoding='utf-8-sig') as f:matches=list(csv.DictReader(f))
    exact=[r for r in matches if r['mode'] in ('original','signed_free','zero_free')]
    assert len(exact)==144 and all(float(x['max_abs'])==0 for x in exact)
    with (out/'Repeat.csv').open(encoding='utf-8-sig') as f:repeat=list(csv.DictReader(f))
    assert len(repeat)==64 and len({r['digest'] for r in repeat})==5
    files=[p for p in base.glob('*/*/*/*') if p.name.lower() in
           ['project.ini','model_00.xml','parameters_00.xml','interface.xml','trace.tsv','console.log']]
    files+=list(base.glob('*/*/*.npz'))
    assert sum(p.name=='trace.tsv' for p in files)==64 and sum(p.suffix=='.npz' for p in files)==48
    dest=base/'Core2012.zip'
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):z.write(p,p.relative_to(base).as_posix())
    with zipfile.ZipFile(dest) as z:
        assert all(z.read(p.relative_to(base).as_posix())==p.read_bytes() for p in files)
    table('Files','name size sha256',[[p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()]
          for p in (dest,native,base/'bin2012_core.exe')])
    print(len(rows),len(exact),len(files))

def production(base,release):
    from native import execute,read,save,setp
    import shutil
    rows=[]
    for rev in revs:
        for mode in ('signed_clamp','original'):
            src=base/rev/mode
            data=trace(src)
            d=base/'production'/rev/mode
            d.mkdir(parents=True)
            for name in ['Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
                shutil.copyfile(src/'1'/name,d/name)
            for name in ('Model_00.xml','Parameters_00.xml'):
                t=read(d/name)
                setp(t.find('Model/Components/Recorder'),ManualModeEnabled=False,ManualModeSwitch=False)
                save(d/name,t)
            ini=d/'Project.ini'
            ini.write_bytes(ini.read_bytes().replace(b'<CalculationMode>1',b'<CalculationMode>3'))
            log=d/'run.log'
            execute(release,d,['-s','-t','2','-S','-x'],log)
            assert not any(line.startswith(b'E') for line in log.read_bytes().splitlines())
            files=sorted((d/'StatisticLog').rglob('*.txt'))
            assert len(files)==17,len(files)
            for p in files:
                v=np.loadtxt(p)
                assert v.shape==(4000,3) and np.array_equal(v[:,0],np.arange(4000))
                delta=np.max(abs(v[:,2]-data[p.stem]))
                assert delta==0,(rev,mode,p.stem,delta)
                rows.append([rev,mode,p.stem,len(v),delta,hashlib.sha256(p.read_bytes()).hexdigest()])
            print(rev,mode,len(files),flush=True)
    table('Production','rev mode signal samples max_abs file_sha256',rows)
    with zipfile.ZipFile(base/'Production2012.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted((base/'production').rglob('*')):
            if p.is_file():z.write(p,p.relative_to(base).as_posix())
    with zipfile.ZipFile(base/'Production2012.zip') as z:assert z.testzip() is None
    table('Release','file sha256',[[p.name,hashlib.sha256(p.read_bytes()).hexdigest()] for p in (release,base/'Production2012.zip')])

if __name__=='__main__':
    base,native,release=(Path(x).resolve() for x in sys.argv[1:])
    main(base,native)
    production(base,release)
