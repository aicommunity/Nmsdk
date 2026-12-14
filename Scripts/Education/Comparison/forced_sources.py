"""Extract only the six N05 MAT recordings and their port maps from verified research archives."""
from pathlib import Path
import zipfile,sys,hashlib
from native_forced import series,root,read_rows

def prepare(dest,base,prior):
    dest.mkdir(exist_ok=False,parents=True)
    records={r['series']:r for r in read_rows(root/'MATLAB/Direct/Archive-Index.csv')}
    for batch,s in series.items():
        rec=records[s]
        with zipfile.ZipFile((prior if batch=='n05precision' else base)/rec['archive']) as z:
            folder=Path(batch)/s[:3]
            outputs={folder/'ports.csv':None}
            for k in ['run1','run2']:
                path=Path(rec[k])
                assert path.parent.parent==folder and path.name=='run.mat'
                outputs[path]=rec[k+'_sha256']
            for relative,sha in outputs.items():
                target=(dest/relative).resolve()
                assert target.is_relative_to(dest)
                target.parent.mkdir(exist_ok=True,parents=True)
                data=z.read(relative.as_posix())
                if sha is not None:assert hashlib.sha256(data).hexdigest()==sha
                target.write_bytes(data)
            assert read_rows(dest/folder/'ports.csv')==read_rows(root/'MATLAB/Direct/Ports'/s[:3]/'ports.csv')
        print(s,'verified',flush=True)

if __name__=='__main__':prepare(*[Path(p).resolve() for p in sys.argv[1:]])
