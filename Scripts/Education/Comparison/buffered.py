"""Single trace stream for the opt-in, sequential research console."""
import os
from pathlib import Path
from native import execute,read,save,setp
import numpy as np

def capture(exe,folder,count,*,in_memory=False):
    folder=folder.resolve()
    dest=folder/'trace.tsv'
    if dest.exists():raise FileExistsError(dest)
    for name in ['Model_00.xml','Parameters_00.xml']:
        tree=read(folder/name)
        setp(tree.find('Model/Components/Recorder'),ManualModeEnabled=True,ManualModeSwitch=False)
        save(folder/name,tree)
    execute(exe,folder,[],folder/'console.log',dict(os.environ,NMSDK_EDUCATION_STEPS=str(count),NMSDK_EDUCATION_TRACE=str(dest)))
    with dest.open(encoding='ascii') as f:
        names=f.readline().strip().split('\t')
        first=f.readline().strip().split('\t')
    assert names[:2]==['tick','clock'] and len(set(names))==len(names)==len(first),names
    widths=[len(a.split()) for a in first]
    data=np.loadtxt(dest,skiprows=1,ndmin=2)
    assert data.shape==(count,sum(widths)) and np.isfinite(data).all()
    assert np.array_equal(data[:,0],np.arange(count))
    assert np.all(np.diff(data[:,1])>0)
    if in_memory:
        cols=np.cumsum([0]+widths)
        return {name:data[:,cols[i]:cols[i+1]] for i,name in enumerate(names)}
    out=folder/'StatisticLog'
    out.mkdir(exist_ok=True)
    j=2
    for name,width in zip(names[2:],widths[2:]):
        assert width>0 and Path(name).name==name and name not in ('.','..')
        p=out/(name+'.txt')
        assert not p.exists()
        np.savetxt(p,np.column_stack([data[:,:2],data[:,j:j+width]]),fmt='%.17g')
        j+=width
