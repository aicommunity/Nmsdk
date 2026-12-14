"""Replay two exported projects or verify their completed traces."""
from model_routes import out,read,full,save,digest
from select_model import unpack
from midpoint import trace,batches
from buffered import capture
from pathlib import Path
import hashlib,sys

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def verify(exe,first,second,run):
    records=[]
    version=sha(exe)
    batch=next(x for x in batches if x['group']=='Fig5')
    project='Midpoint/Fig5/32000'
    steps=round(32000*batch['stop_s'])
    if run:
        unpack(out,project,first)
        capture(exe,first,steps)
    for case in batch['cases']:
        x=trace(first,case,32000,4)
        assert len(x)==steps
        key=digest(x.tobytes())
        row,=[r for r in read('Model-History/Matched-Cases.csv') if r['project']==project and r['case']==case['id']]
        assert key==row['numeric_sha256']
        records.append(dict(project=project,signal=case['id'],ticks=steps,original_console=row['console_sha256'],
                            replay_console=version,original=row['numeric_sha256'],replayed=key))
    project='N05/Y2021T200K2/32000'
    r=next(r for r in read(full+'Runs.csv') if r['Hz']=='32000')
    if run:
        unpack(out,project,second)
        capture(exe,second,int(r['ticks']),in_memory=True)
    key=sha(second/'trace.tsv')
    assert key==r['trace_sha256']
    records.append(dict(project=project,signal='trace.tsv',ticks=r['ticks'],original_console=r['exe_sha256'],
                        replay_console=version,original=r['trace_sha256'],replayed=key))
    save('Matched-Replay',records)

if __name__=='__main__':
    folder=Path(sys.argv[2])
    verify(Path(sys.argv[1]).resolve(),folder/'Fig5',folder/'N05',True)
