"""Verify the assembled MATLAB bundle, including each signal in both repetitions."""
import csv,hashlib,sys,zipfile
from pathlib import Path

def library_first(folder,audit,outputs):
    ledger=audit/'Library-First.csv'
    if not ledger.is_file():return
    with ledger.open(encoding='utf-8-sig') as file:transactions=list(csv.DictReader(file))
    copies={}
    for name in ['NeuroMatlab-inputs.zip','NeuroMatlab-2015-inputs.zip']:
        with zipfile.ZipFile(folder/name) as f:
            rev=f.read('REVISION.txt').decode().strip()
            copies[rev]={key:hashlib.sha256(f.read(key)).hexdigest() for key in f.namelist() if key!='REVISION.txt'}
    logs={};seen=set()
    for r in transactions:
        label=r['log']
        if label not in logs:logs[label]=outputs.read(label).decode('utf-8',errors='replace').splitlines()
        log=logs[label]
        i,j,k=[int(r[key])-1 for key in ('library_line','model_line','sim_line')]
        assert 0<=i<j<k<len(log)
        assert log[i].startswith('LIBRARY ') and log[i].replace('\\','/').endswith('/'+r['batch']+'/NeuroMatlab/NeuroModelerLibrary.mdl')
        assert log[j].startswith('MODEL ') and log[j].split(' ',2)[2]==r['source']
        assert log[k]=='SIM {simulated} {mode} {Hz} #{repeat}'.format(**r)
        assert not any(line.startswith('LIBRARY ') for line in log[i+1:k])
        assert not any(line.startswith('MODEL ') for line in log[j+1:k])
        origin=copies[r['revision']]
        assert len(origin)==int(r['checked_files']) and origin['NeuroModelerLibrary.mdl']==r['library_sha256']
        assert origin[r['source']]==r['model_sha256']
        key='{batch}/'.format(**r)+r['id'].zfill(3)+'/{mode}_{Hz}_{repeat}/run.mat'.format(**r)
        assert key not in seen and hashlib.sha256(outputs.read(key)).hexdigest()==r['mat_sha256']
        seen.add(key)
    assert seen=={f for f in outputs.namelist() if f.endswith('/run.mat')}
    print(len(seen),'library loads linked to simulations')

def check(folder):
    table=folder/'SHA256SUMS.txt'
    listed=set()
    for row in table.read_text(encoding='utf8').splitlines():
        sha,name=row.split('  ',1)
        p=(folder/name).resolve()
        assert p.is_relative_to(folder) and p not in listed
        with p.open('rb') as src:assert hashlib.file_digest(src,'sha256').hexdigest()==sha,p
        listed.add(p)
    assert listed=={p for p in folder.rglob('*') if p.is_file() and p!=table}
    audit=folder/'Neuron-Models-Comparison/MATLAB/Direct'
    frames=folder/'N05-UNet'
    if frames.is_dir():
        study=audit.parents[1]/'Results/2015/Frame'
        def ledger(name):
            with (study/name).open(encoding='utf-8-sig') as file:return list(csv.DictReader(file))
        entries=ledger('Raw.csv')
        repeats=ledger('Repeat.csv')
        assert len(entries)==30 and len(repeats)==60 and len(list(frames.glob('*/*.npz')))==30
        for row in entries:
            name,hz=row['group'],row['Hz']
            archive=frames/name/(hz+'.npz')
            with archive.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['archive_sha256']
            a,b=[r for r in repeats if (r['group'],r['Hz'])==(name,hz)]
            assert a['repeat']=='1' and b['repeat']=='2' and all(a[k]==b[k] for k in a if k!='repeat')
            for xml in ('Model','Parameters'):
                f=frames/name/hz/(xml+'_00.xml')
                assert hashlib.sha256(f.read_bytes()).hexdigest()==a[xml.lower()+'_sha256']
        print('30 paired N05 arrays and XML inputs verified')
    expected={}
    manifests=['Signal-Repeat.csv','N02-Repeat.csv']
    if (audit/'N03-Repeat.csv').is_file():manifests.append('N03-Repeat.csv')
    if (audit/'N05-Repeat.csv').is_file():manifests.append('N05-Repeat.csv')
    if (audit/'CEUR-Repeat.csv').is_file():
        manifests.append('CEUR-Repeat.csv')
        with zipfile.ZipFile(folder/'NeuroMatlab-2015-inputs.zip') as archive:
            with (audit.parent/'Sources2015.csv').open(encoding='utf-8-sig') as file:
                source=list(csv.DictReader(file))
            assert len(source)==33
            assert set(archive.namelist())=={r['model'] for r in source}|{'REVISION.txt'}
            for r in source:
                assert hashlib.sha256(archive.read(r['model'])).hexdigest()==r['sha256']
                assert archive.read('REVISION.txt').decode().strip()==r['revision']
    if (audit/'Long-Repeat.csv').is_file():manifests.append('Long-Repeat.csv')
    if (audit/'Special-Repeat.csv').is_file():manifests.append('Special-Repeat.csv')
    if (audit/'N01-Repeat.csv').is_file():manifests.append('N01-Repeat.csv')
    if (audit/'Scale-Repeat.csv').is_file():manifests.append('Scale-Repeat.csv')
    if (audit/'Ratio-Repeat.csv').is_file():manifests.append('Ratio-Repeat.csv')
    for name in manifests:
        with (audit/name).open(encoding='utf-8-sig') as file:
            for r in csv.DictReader(file):
                assert r['first_sha256']==r['second_sha256']
                for rep in ('1','2'):
                    key=(r['series'],rep,r['signal'])
                    assert key not in expected
                    expected[key]=r['first_sha256']
    count=len(expected)
    expected_runs={(series,rep) for series,rep,_ in expected}
    runs=set()
    with zipfile.ZipFile(folder/'Simulink-runs.zip') as archive:
        library_first(folder,audit,archive)
        for entry in archive.namelist():
            parts=Path(entry).parts
            if len(parts)!=4:continue
            _,mid,run,name=parts
            mode,hz,rep=run.rsplit('_',2)
            series=f'{mid}-{mode}-{hz}'
            if name=='run.mat':
                assert archive.getinfo(entry).file_size and (series,rep) not in runs
                runs.add((series,rep))
            if name.startswith('b') and name.endswith('.csv'):
                key=(series,rep,Path(name).stem)
                assert hashlib.sha256(archive.read(entry)).hexdigest()==expected.pop(key),entry
    assert not expected and runs==expected_runs,(len(expected),runs^expected_runs)
    expected_counts={2:(96,9630),3:(102,9690),4:(118,9786),5:(142,9984),6:(154,10060),7:(162,10158),8:(168,10192),9:(180,10268),10:(192,10388)}[len(manifests)]
    assert (len(runs),count)==expected_counts,(len(runs),count)
    print(len(listed),'hashed files,',len(runs),'MAT files,',count,'signals verified')

if __name__=='__main__':check(Path(sys.argv[1]).resolve())
