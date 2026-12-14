"""Bundle the 24 linked N03 solver controls without redistributing the model."""
from pathlib import Path
import sys,zipfile,collections,re
from n03_resolution import design,table,dest

def pack(folder,archive):
    log=folder.with_suffix('.log').read_bytes().decode('utf-8',errors='replace')
    assert log.index('LIBRARY ')<log.index('MODEL 15 ')<log.index('SIM ')
    assert log.count('EXPORTED 10 signals')==24 and 'FAILED ' not in log
    warnings=collections.Counter()
    for text in re.findall(r'Warning: (.*?)\]\x08',log,re.S):
        warnings[' '.join(text.split())]+=1
    assert sum(warnings.values())==log.count('Warning:')>0
    assert all('is not connected' in key or 'temporarily increased' in key for key in warnings)
    table(dest+'/Warnings','message count',sorted(warnings.items()))
    archive.mkdir(exist_ok=True,parents=True)
    file=archive/'Simulink-resolution.zip'
    with zipfile.ZipFile(file,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        def add(f):
            z.write(f,'n03resolution/'+f.relative_to(folder).as_posix())
        add(folder/'environment.mat')
        p=folder/'015'
        for n in ('ports.csv','original.mat','source.txt'):add(p/n)
        for exp,h in design:
            for i in [1,2]:
                d=p/f'D_{exp}_{h}_0_{i}'
                for f in sorted(d.iterdir()):
                    if f.suffix in ('.csv','.mat'):add(f)
    with zipfile.ZipFile(file) as z:
        assert sum(k.endswith('/run.mat') for k in z.namelist())==24
        assert z.testzip() is None
        print(len(z.namelist()),file.stat().st_size)
if __name__=='__main__':pack(*map(Path,sys.argv[1:]))
