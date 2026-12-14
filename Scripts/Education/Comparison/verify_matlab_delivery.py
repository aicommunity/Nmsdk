"""Verify the distributed MATLAB recordings for all three campaign indexes."""
import csv
import hashlib
from pathlib import Path
import sys
import zipfile
from collections import defaultdict

root=Path(__file__).resolve().parents[3]/'Docs/Audit/Neuron-Models-Comparison'
direct=root/'MATLAB/Direct'


def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def verify(parent):
    records=defaultdict(list)
    by_name={}
    for name in ('Index','Supplement','NEU12'):
        for r in rows(direct/f'Archive-{name}.csv'):
            assert r['series'] not in by_name
            by_name[r['series']]=r
            records[r['archive']].append(r)
    assert len(by_name)==202 and len(records)==7
    expected=defaultdict(dict)
    for ledger in sorted({r['ledger'] for r in by_name.values()}):
        path=(root if '/' in ledger else direct)/ledger
        for line in rows(path):
            if 'series' in line:
                key=line['series']
                assert line['first_sha256']==line['second_sha256']
                filename=line['signal']+'.csv'
                sha=line['first_sha256']
            else:
                candidates=[r for r in records_for(ledger,by_name) if
                            r['run1'].split('/')[2].rsplit('_',2)[0]==line['mode'] and
                            ('pair' not in line or r['run1'].split('/')[0]==line['pair'])]
                row,=candidates
                key=row['series']
                filename=line['file']
                sha=line['sha256_both']
            assert filename not in expected[key] and by_name[key]['ledger']==ledger
            expected[key][filename]=sha
    assert set(expected)==set(by_name)
    assert sum(map(len,expected.values()))==6537
    for name,group in sorted(records.items()):
        # Older deliveries may have the same basename and only a subset of runs.
        choices=[parent/name] if (parent/name).is_file() else sorted(parent.glob('*/'+name))
        for path in choices:
            with zipfile.ZipFile(path) as archive:
                files=set(archive.namelist())
                if not all(r[k] in files for r in group for k in ('run1','run2')):
                    continue
                assert len(files)==len(archive.namelist())
                for r in group:
                    signals=expected[r['series']]
                    assert len(signals)==int(r['pairs'])
                    size=0
                    for k in ('run1','run2'):
                        mat=r[k]
                        assert hashlib.sha256(archive.read(mat)).hexdigest()==r[k+'_sha256']
                        prefix=mat.removesuffix('run.mat')
                        for signal,sha in signals.items():
                            raw=archive.read(prefix+signal)
                            assert hashlib.sha256(raw).hexdigest()==sha,(name,mat,signal)
                            size+=len(raw)
                    assert size==int(r['csv_bytes_total']),(r,size)
                print(name,len(group),flush=True)
                yield [name,len(group),2*len(group),sum(int(r['pairs']) for r in group),
                       sum(int(r['csv_bytes_total']) for r in group),path.stat().st_size,digest(path)],path
                break
        else:
            raise FileNotFoundError(name)


def records_for(ledger,by_name):
    return [r for r in by_name.values() if r['ledger']==ledger]


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    results=list(verify(Path(sys.argv[1])))
    header='archive series runs signal_pairs csv_bytes archive_bytes archive_sha256'.split()
    with (direct/'Archive-Verified.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([header,*[r for r,p in results]])
    for r,p in results: print(p)
