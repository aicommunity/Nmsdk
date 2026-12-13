"""Store verified native schedules, numeric arrays and changes relative to the prior supplement."""
import zipfile,shutil,re
from native_forced import Path,read_rows,np,sys,digest,checksum,root,target
from supplement import git
from native_iteration_reload import ordered_hash

def create(dest,base,prior,mat=Path('.lab/mw')):
    assert not dest.exists() and base.parent==prior.parent
    assert digest(prior/'SHA256SUMS.txt')=='ae0f3df3f791a5caa59d5ad7865c49433513582c7347cf7f654477cac7ee3a4a'
    versions=read_rows(prior/'Versions.csv')
    commit=git('.','rev-parse','HEAD')
    for r in versions:
        repo=r['repo']
        expected=r['current'] if repo!='.' else commit
        assert git(repo,'rev-parse','HEAD')==expected and git(repo,'branch','--show-current')=='work/nm-education'
        assert not git(repo,'status','--porcelain')
    prev='220c24adaa08514c9f49161dbcd32b2e357927ff'
    git('.','merge-base','--is-ancestor',prev,commit)
    assert commit!=prev
    files=list(map(Path,git('.','diff','--name-only','-z',prev,commit).split(chr(0))[:-1]))
    assert files and all(p.is_file() for p in files)
    dest.mkdir()
    with zipfile.ZipFile(dest/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.as_posix())
    with zipfile.ZipFile(dest/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in files)
    for p in files:
        if p.is_relative_to(target):shutil.copyfile(p,dest/p.name)
    shutil.copyfile(root/'Figures/N05-Forced.svg',dest/'N05-Forced.svg')
    shutil.copyfile(root/'MATLAB/Direct/Archive-Index.csv',dest/'Archive-Index.csv')
    for f in ['return-bits.log','return-bits.csv']:
        if f.endswith('.log') and not (mat/f).exists():continue
        shutil.copyfile(mat/f,dest/f)
    ref=Path('.lab/forced-reference')
    for r in read_rows(target/'Reference-Repeat.csv'):
        assert digest(ref/'input.txt')==r['input_sha256']
        assert digest(ref/(r['mode']+'.txt'))==r['repeated_output_sha256']
    for name in ['input.txt','RK4.txt','RK4-cuts.txt']:shutil.copyfile(ref/name,dest/name)
    def write(z,path,row,arrays=True,trace=False):
        assert digest(path/'trace.tsv')==row['trace_sha256']
        with np.load(path/'states.npz') as data:
            assert checksum(data)==row['arrays_sha256']
        for field,k in [('Model_00.xml','model_sha256'),('Parameters_00.xml','parameters_sha256')]:
            if k in row:assert digest(path/field)==row[k]
        names=['project.ini','Interface.xml','Model_00.xml','Parameters_00.xml','checked.json',
               'ReturnLevel.ini','ReturnTimes.ini']
        if (path/'ForwardLevel.ini').exists():names+=['ForwardLevel.ini','ForwardTimes.ini']
        if trace:names.append('trace.tsv')
        for key in names:z.write(path/key,(path/key).relative_to('.lab').as_posix())
        if arrays:z.write(path/'states.npz',(path/'states.npz').relative_to('.lab').as_posix(),compress_type=zipfile.ZIP_STORED)
    with zipfile.ZipFile(dest/'Forced.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        runs=read_rows(target/'Runs.csv')
        assert len(runs)==52
        for r in runs:
            path=Path('.lab/native-forced')/r['batch']/r['Hz']/r['mode']/r['repeat']
            if r['repeat']=='2':
                for key in ['arrays_sha256','trace_sha256','batch','mode','Hz']:assert r[key]==first[key]
            else:first=r
            write(z,path,r,r['repeat']=='1',r['batch']=='n05precision' and r['Hz']=='32000' and r['mode']=='mean' and r['repeat']=='1')
        seen={}
        for r in read_rows(target/'Conductance.csv'):
            path=Path('.lab/forced-g')/r['batch']/r['Hz']/r['mode']
            pair=(r['arrays_sha256'],r['trace_sha256'])
            if path in seen:assert pair==seen[path]
            else:write(z,path,r)
            seen[path]=pair
        assert len(seen)==14
    with zipfile.ZipFile(dest/'Loop.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        passes=read_rows(target/'Mean-Iterations.csv')
        for r in passes:
            write(z,Path('.lab/forced-loop')/r['Hz']/r['step'],r,True,r['step']=='repeat')
        assert passes[-1]['arrays_sha256']==passes[-2]['arrays_sha256']
    with zipfile.ZipFile(dest/'Reopened.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        source=Path('.lab/native-forced/n05precision/32000/mean/1/trace.tsv')
        for r in read_rows(target/'Relocated.csv'):
            path=Path('.lab/forced-reload')/r['save']
            assert digest(path/'trace.tsv')==r['trace_sha256']
            assert ordered_hash(source,path/'trace.tsv')==(r['reordered_sha256'],r['original_columns_by_index'])
            for key in ['project.ini','Interface.xml','Model_00.xml','Parameters_00.xml','ReturnLevel.ini',
                        'ReturnTimes.ini','ForwardLevel.ini','ForwardTimes.ini','trace.tsv']:
                z.write(path/key,r['save']+'/'+key)
    for p in dest.glob('*.zip'):
        with zipfile.ZipFile(p) as z:assert z.testzip() is None
    local=(target/'README-RU.md').read_text(encoding='utf8')
    local=local.replace('../../../../../MATLAB/Direct/Archive-Index.csv','Archive-Index.csv')
    local=local.replace('../../../../../Figures/N05-Forced.svg','N05-Forced.svg')
    local=local.replace('../README-RU.md','../'+prior.name+'/Neuron-Models-Comparison/Results/2015/Frame/NativeEdges/README-RU.md')
    local+=f"""
## Состав дополнения

Версия Nmsdk {commit}. Для восстановления рабочей копии последовательно извлеките исходники из [основного комплекта](../{base.name}/Neuron-Models-Comparison/README-RU.md), [предыдущего дополнения](../{prior.name}/README-RU.md) и текущего Source-delta.zip. Текущий архив содержит изменённые файлы от корня Nmsdk. Версии трёх сабмодулей сохранены с прошлого дополнения. Полные исходные записи Simulink хранятся в Simulink-runs.zip основного комплекта и Simulink-precision.zip предыдущего дополнения.

В Forced.zip содержатся копии обоих запусков по 26 конфигурациям, 26 наборов численных массивов после проверки равенства повторов и 14 дополнительных записей с регистрацией проводимости. Loop.zip включает все {len(passes)} проходов замкнутой пары, Reopened.zip содержит четыре повторные загрузки. Для переноса используйте native_iteration.py --relocate и новый каталог проекта.
"""
    for link in re.findall(r'\]\(([^)]+)\)',local):
        check=base.parent/dest.name if link.startswith('../') else dest
        assert (check/link).resolve().exists(),link
    (dest/'README-RU.md').write_text(local,encoding='utf-8')
    manifest=dest/'SHA256SUMS.txt'
    with manifest.open('x',encoding='utf8') as f:
        for p in sorted(dest.iterdir()):
            if p!=manifest:f.write(digest(p)+'  '+p.name+'\n')
    print(commit,len(files),digest(manifest))

if __name__=='__main__':create(*[Path(p).resolve() for p in sys.argv[1:]])
