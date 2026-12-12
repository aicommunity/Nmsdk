"""Verify the assembled MATLAB bundle, including each signal in both repetitions."""
import csv,hashlib,sys,zipfile
from pathlib import Path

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
    expected={}
    manifests=['Signal-Repeat.csv','N02-Repeat.csv']
    if (audit/'N03-Repeat.csv').is_file():manifests.append('N03-Repeat.csv')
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
    expected_counts=(102,9690) if len(manifests)==3 else (96,9630)
    assert (len(runs),count)==expected_counts,(len(runs),count)
    print(len(listed),'hashed files,',len(runs),'MAT files,',count,'signals verified')

if __name__=='__main__':check(Path(sys.argv[1]).resolve())
