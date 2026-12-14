"""Pack both Simulink runs and cross-check every exported CSV against its ledger."""
from switch_history_package import write_raw,Path,zipfile,table,root,sys,hashlib
from multistate_results import rows
def archive(base,grid,target):
    folder=root/'Results/NEU12'
    files=[(base/'aff1','aff1'),(base/'aff2','aff2')]+[(p,p.name) for p in sorted(grid.glob('Grid_*'))]
    assert len(files)==11
    if not target.exists():write_raw(target,files)
    index=[]
    with zipfile.ZipFile(target) as z:
        def checksum(name):return hashlib.sha256(z.read(name)).hexdigest()
        assert z.testzip() is None
        for name in sorted(z.namelist()):
            if not name.endswith('_0_1/run.mat'):continue
            batch,model,trial,_=name.split('/')
            mode=trial[:-4]
            source='GridSignals.csv' if mode.startswith('Grid') else 'Signals.csv'
            signals=[r for r in rows(folder/source) if r['mode']==mode]
            assert signals
            other=name.replace('_0_1/run.mat','_0_2/run.mat')
            size=0
            for key in (name,other):
                for signal in signals:
                    f=key[:-7]+signal['file']
                    assert checksum(f)==signal['sha256_both']
                    size+=z.getinfo(f).file_size
            index.append([f'{model}-{mode}-0',target.name,'Results/NEU12/'+source,len(signals),size,
                          name,checksum(name),other,checksum(other)])
    assert len(index)==len(set(r[0] for r in index))==16 and sum(r[3] for r in index)==525
    table('MATLAB/Direct/Archive-NEU12','series archive ledger pairs csv_bytes_total run1 run1_sha256 run2 run2_sha256',index)
if __name__=='__main__':archive(*(Path(p) for p in sys.argv[1:]))
