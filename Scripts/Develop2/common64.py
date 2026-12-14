"""Recalculate the MATLAB, PulseLib, Article and Python comparisons on the common grid."""
from pathlib import Path
import sys
import shutil
from validate import sdk, rows, write
import table2022_common as study

def report(work):
    assert work.is_relative_to(sdk/'.lab') and __debug__
    folder = work/'common64'
    folder.mkdir(exist_ok=True)
    records = []
    for r in rows(work/'Matrix-Runs.csv'):
        if r['Hz']!='64000':
            continue
        if r['repeat']=='1':
            shutil.copyfile(work/'matrix'/(r['group']+'-64000')/'1/signals.npz',folder/(r['group']+'.npz'))
        records.append([r[k] for k in ('group','Hz','repeat','console_sha256','current_sha256','signals','ticks')])
    write(folder/'Runs.csv','group Hz trial exe_sha256 sha256 signals samples',records)
    study.folder=folder
    def output(label,fields,items):
        path=folder/(label.split('/')[-1]+'.csv')
        write(path,fields,items)
        reference=rows(study.dest/'Common64'/path.name)
        actual=rows(path)
        assert reference==actual, (path, next(((i,x,y) for i,(x,y) in enumerate(zip(reference,actual)) if x!=y),None))
    study.table=output
    study.report()
    assert all(r['curve_pass']==r['response_pass']=='True' for r in rows(folder/'Summary.csv'))

if __name__ == '__main__':
    report(Path(sys.argv[1]).resolve())
