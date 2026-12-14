"""Archive measured arrays and schedules in a fresh supplement to N05-Forced."""
import zipfile,shutil,re,csv
from native_closure import Path,np,sys,digest,checksum,target
from native_forced import root,read_rows
from supplement import git
from native_iteration_reload import ordered_hash

def create(dest,prior,edges):
    assert not dest.exists() and dest.parent==prior.parent==edges.parent
    assert digest(prior/'SHA256SUMS.txt')=='12b8febb9f220f58798779eeeacf3a0c075fc10f5b812f1376eb496b58698b24'
    assert digest(edges/'SHA256SUMS.txt')=='ae0f3df3f791a5caa59d5ad7865c49433513582c7347cf7f654477cac7ee3a4a'
    prev='4e2ecf20d8dc4d358eb46958a19a3ab7fff5471e'
    commit=git('.','rev-parse','HEAD')
    versions=read_rows(edges/'Versions.csv')
    for r in versions:
        repo=r['repo']
        r['parent']=r['current'] if repo!='.' else prev
        if repo=='.':r['current']=commit
        assert git(repo,'rev-parse','HEAD')==r['current'] and git(repo,'branch','--show-current')=='work/nm-education'
        assert not git(repo,'status','--porcelain')
    git('.','merge-base','--is-ancestor',prev,commit)
    files=list(map(Path,git('.','diff','--name-only','-z',prev,commit).split(chr(0))[:-1]))
    assert files and all(p.is_file() for p in files)
    dest.mkdir()
    with (dest/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(versions[0]))
        w.writeheader();w.writerows(versions)
    with zipfile.ZipFile(dest/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.as_posix())
    with zipfile.ZipFile(dest/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in files)
    for p in files:
        if p.is_relative_to(target) or p.name.startswith('Fast-'):shutil.copyfile(p,dest/p.name)
    shutil.copyfile(root/'Figures/N05-Closure.svg',dest/'N05-Closure.svg')
    for file,col in [('request.txt','input_sha256'),('reply.txt','repeated_sha256')]:
        p=Path('.lab/native-closure/paired')/file
        assert all(digest(p)==r[col] for r in read_rows(target/'Reference.csv'))
        shutil.copyfile(p,dest/file)
    def add(z,p):
        z.write(p,p.relative_to('.lab').as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix=='.npz' else zipfile.ZIP_DEFLATED)
    common=['project.ini','Interface.xml','Model_00.xml','Parameters_00.xml']
    runs=read_rows(target/'Runs-64000.csv')
    with zipfile.ZipFile(dest/'Closure.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for r in runs:
            folder=Path('.lab/native-closure/64000')/r['mode']/r['step']
            for name,key in [('trace.tsv','trace'),('Model_00.xml','model'),('Parameters_00.xml','parameters')]:
                assert digest(folder/name)==r[key+'_sha256']
            with np.load(folder/'states.npz') as data:assert checksum(data)==r['arrays_sha256']
            for file in common+['checked.json','states.npz']:add(z,folder/file)
            if not r['step'].startswith('direct'):
                for file in ['ReturnLevel.ini','ReturnTimes.ini']:add(z,folder/file)
            if r['step'] in ('direct','repeat'):add(z,folder/'trace.tsv')
        for r in read_rows(target/'Inputs.csv'):
            if r['Hz']=='32000':
                path=Path(r['path'])
                with np.load(path) as data:assert checksum(data)==r['arrays_sha256']
                add(z,path)
    with zipfile.ZipFile(dest/'Reopened.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        source=Path('.lab/native-closure/64000/mean/repeat/trace.tsv')
        for r in read_rows(target/'Relocated.csv'):
            folder=Path('.lab/closure-reloaded')/r['save']
            assert digest(folder/'trace.tsv')==r['trace_sha256']
            assert ordered_hash(source,folder/'trace.tsv')==(r['reordered_sha256'],r['original_columns_by_index'])
            for file in common+['ReturnLevel.ini','ReturnTimes.ini','trace.tsv']:add(z,folder/file)
    for p in dest.glob('*.zip'):
        with zipfile.ZipFile(p) as z:assert z.testzip() is None
    local=(target/'README-RU.md').read_text(encoding='utf8')
    local=local.replace('../../../../../Figures/N05-Closure.svg','N05-Closure.svg')
    local=local.replace('../Forced/README-RU.md','../'+prior.name+'/README-RU.md')
    local+=f"""
## Состав комплекта

Версия Nmsdk {commit}. В дополнение к [комплекту с заданными сигналами](../{prior.name}/README-RU.md) извлеките Source-delta.zip в корень копии проекта. В Versions.csv указаны версии репозиториев. Исходные контейнеры MATLAB находятся в ранее опубликованных комплектах, их точные времена переключения приведены в return-bits.csv предыдущего дополнения.

В Closure.zip находятся численные массивы всех {len(runs)} запусков на 64 кГц, четыре исходные записи на 32 кГц, параметры и расписания переключений. В Reopened.zip сохранены четыре контрольных чтения. Для переноса проекта с файловыми источниками используйте native_iteration.py --relocate и новый каталог проекта. Файлы request.txt и reply.txt содержат вход и выход пары эталонных ядер. Отдельная [проверка исторических регистраций](Fast-RU.md) относится к другой серии компонентов.
"""
    for link in re.findall(r'\]\(([^)]+)\)',local):
        assert (dest/link).resolve().exists(),link
    (dest/'README-RU.md').write_text(local,encoding='utf-8')
    manifest=dest/'SHA256SUMS.txt'
    with manifest.open('x',encoding='utf8') as f:
        for p in sorted(dest.iterdir()):
            if p!=manifest:f.write(digest(p)+'  '+p.name+'\n')
    print(commit,len(files),digest(manifest))

if __name__=='__main__':create(*[Path(p).resolve() for p in sys.argv[1:]])
