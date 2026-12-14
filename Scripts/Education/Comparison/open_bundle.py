"""Store actual N05 time series together with their measured control hashes."""
from pathlib import Path
import hashlib,zipfile,csv,gzip
from inertia import checksum
import numpy as np

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def extend(target,comparison):
    frame=comparison/'Results/2015/Frame'
    base=Path('.lab/mw/n05tol11')
    signed=rows(comparison/'MATLAB/Direct/Open35-Repeat.csv')
    assert len(signed)==6 and len(list(base.glob('*/*/run.mat')))==2
    for row in signed:
        model,mode=row['series'].removesuffix('-0-tol11').split('-',1)
        for rep in [1,2]:
            assert sha(base/model/f'{mode}_0_{rep}'/(row['signal']+'.csv'))==row['first_sha256']==row['second_sha256']
    with zipfile.ZipFile(target/'Simulink-open35.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for pattern in ['environment.mat','versions.csv','*/source.txt','*/original.mat',
                        '*/ports.csv','*/*/run.mat','*/*/*.csv','*/*/solver.mat']:
            for p in sorted(base.glob(pattern)):z.write(p,p.relative_to(base.parent).as_posix())
        z.write(base.with_suffix('.log'),'n05tol11.log')
        assert gzip.decompress((frame/'Coupled/Open35/MAT-Edges.csv.gz').read_bytes())==(base.parent/'open35-bits.csv').read_bytes()
        z.write(base.parent/'open35-bits.csv','open35-bits.csv')
        z.write(base.parent/'open35-bits.log','open35-bits.log')
    base=Path('.lab/response35')
    with zipfile.ZipFile(target/'Open35.zip','x') as z:
        for row in rows(frame/'Coupled/Open35/Repeat.csv'):
            path=base/(row['mode']+'-'+row['Hz']+'.txt.gz')
            assert sha(path)==row['archive_sha256']
            with gzip.open(path) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['first_sha256']==row['second_sha256']
            z.write(path,path.name)
            z.write(path.with_suffix('').with_suffix('.json'),path.name.removesuffix('.txt.gz')+'.json')
        for row in rows(frame/'Coupled/Open35/Decimal.csv')+rows(frame/'Coupled/Open35/Refined-Decimal.csv')+rows(frame/'Coupled/Open35/MAT-Decimal.csv'):
            path=base/'decimal'/(row['id']+'.txt')
            assert sha(path)==row['times_sha256']
            z.write(path,'decimal/'+path.name)
    base=Path('.lab/native-edge-series')
    with zipfile.ZipFile(target/'UNet-edges.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for row in rows(frame/'NativeEdges/Repeat.csv'):
            path=base/row['group']/(row['Hz']+'-'+row['mode']+'-'+row['repeat'])
            for name,col in [('Model_00.xml','model_sha256'),('Parameters_00.xml','parameters_sha256'),('trace.tsv','trace_sha256')]:
                assert sha(path/name)==row[col]
            if row['repeat']=='1':
                with np.load(path/'signals.npz') as data:assert checksum(data)==row['numeric_sha256']
                for name in ['signals.npz','Model_00.xml','Parameters_00.xml','Interface.xml','project.ini']:
                    z.write(path/name,(path/name).relative_to(base).as_posix())
        save=Path('.lab/native-edge-validation')
        for row in rows(frame/'NativeEdges/SaveCycles.csv'):
            path=save/(row['mode']+'-'+row['cycle'])
            assert sha(path/row['file'])==row['xml_sha256']
            with np.load(path/'states.npz') as data:assert checksum(data)==row['arrays_sha256']
        for path in sorted(save.glob('*-?')):
            for name in ['states.npz','Model_00.xml','Parameters_00.xml','Interface.xml','project.ini']:
                z.write(path/name,'cycles/'+path.name+'/'+name)
    base=Path('.lab/native-iteration')
    with zipfile.ZipFile(target/'UNet-iterations.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for row in rows(frame/'NativeEdges/Iterations.csv'):
            path=base/row['group']/row['Hz']/row['step']
            arrays=path/'states.npz'
            assert sha(path/'trace.tsv')==row['trace_sha256']
            with np.load(arrays) as data:
                assert checksum(data)==row['arrays_sha256']
                def wave(source,offsets):return checksum({'return':np.column_stack([data[source],data[offsets]])})
                assert wave('ReturnLevel.Output','ReturnTimes.Output')==row['input_sha256']
                assert wave('NRenshaw.LTZone.Output','NRenshaw.LTZone.SwitchOffset')==row['output_sha256']
            z.write(arrays,arrays.relative_to(base).as_posix(),compress_type=zipfile.ZIP_STORED)
            if row['step']=='repeat':
                z.write(path/'trace.tsv',(path/'trace.tsv').relative_to(base).as_posix())
            for name in ['ReturnLevel.ini','ReturnTimes.ini','Model_00.xml','Parameters_00.xml','Interface.xml','project.ini','checked.json']:
                z.write(path/name,(path/name).relative_to(base).as_posix())
    for name in ['Simulink-open35','Open35','UNet-edges','UNet-iterations']:
        with zipfile.ZipFile(target/(name+'.zip')) as z:assert z.testzip() is None
