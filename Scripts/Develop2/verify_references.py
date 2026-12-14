"""Verify the frozen MATLAB and Python controls. Do not write to the original audit."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
import numpy as np

sdk = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(sdk/'Scripts/Education/Comparison'))
from verify_matlab_delivery import verify, root

def main(archive, work):
    assert __debug__ and sdk == Path.cwd() and work.is_relative_to(sdk/'.lab')
    work.mkdir(parents=True,exist_ok=True)
    records = [r for r,p in verify(archive)]
    assert len(records)==7 and sum(r[3] for r in records)==6537
    with (work/'References.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['archive','series','runs','signal_pairs','csv_bytes','archive_bytes','archive_sha256'])
        w.writerows(records)
    p=root/'Results/Table2022'
    hashes=[]
    for name in ('Independent.npz','Passive.npz'):
        asset = p/name
        original = subprocess.check_output(['git','rev-parse','1.2.3.0:'+asset.relative_to(sdk).as_posix()]).strip()
        current = subprocess.check_output(['git','hash-object','--no-filters',str(asset)]).strip()
        assert current == original
        with np.load(asset) as f:
            assert len(f.files)>0 and all(np.isfinite(f[k]).all() for k in f.files)
            hashes.append([name,len(f.files),hashlib.sha256(asset.read_bytes()).hexdigest(),original.decode()])
    with (work/'Python-References.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['archive','arrays','sha256','git_object'])
        w.writerows(hashes)
    print('Python and MATLAB reference checks passed')

if __name__ == '__main__':
    main(*(Path(x).resolve() for x in sys.argv[1:]))
