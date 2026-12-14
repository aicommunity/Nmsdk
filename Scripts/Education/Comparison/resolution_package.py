"""Package the N03 solver controls, source delta and original signal records."""
from supplement import git,sha,Path,sys,zipfile,csv
from n03_resolution import root,dest as results
from hashlib import sha256
import shutil,re

def bundle(dest,prior,archive):
    assert prior.parent==dest.parent and not dest.exists()
    assert sha(prior/'SHA256SUMS.txt')=='659f681c62879d9ec925cd9fb49bd1b3a2da2b4d50d27d827b4569a5b640c3a1'
    with (prior/'Versions.csv').open(encoding='utf-8-sig') as f:
        previous={r['repo']:r['current'] for r in csv.DictReader(f)}
    assert previous['.']=='51a8afb6acbe5e9c9812ecf3a87a98e92051bd31'
    changes=[];versions=[]
    for repo,parent in previous.items():
        assert git(repo,'branch','--show-current')=='work/nm-education' and not git(repo,'status','--porcelain')
        commit=git(repo,'rev-parse','HEAD')
        git(repo,'merge-base','--is-ancestor',parent,commit)
        if repo!='.':assert git('.','rev-parse','HEAD:'+repo)==commit
        versions.append([repo,parent,commit])
        for name in git(repo,'diff','--name-only','-z',parent,commit).split(chr(0)):
            if not name or (repo=='.' and name in previous):continue
            p=Path(repo)/name
            assert p.is_file()
            changes.append(p)
    assert root/results/'README-RU.md' in changes
    dest.mkdir()
    with (dest/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['repo','parent','current']);w.writerows(versions)
    with zipfile.ZipFile(dest/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in changes:z.write(p,p.as_posix())
    with zipfile.ZipFile(dest/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in changes)
    for p in (root/results).glob('*.csv'):shutil.copyfile(p,dest/p.name)
    for name in ['Resolution-Repeat.csv','Archive-Index.csv']:
        shutil.copyfile(root/'MATLAB/Direct'/name,dest/name)
    shutil.copyfile(root/'Figures/N03-Resolution.svg',dest/'N03-Resolution.svg')
    data=archive/'Simulink-resolution.zip'
    shutil.copyfile(data,dest/data.name)
    assert sha(data)==sha(dest/data.name)
    with zipfile.ZipFile(dest/data.name) as z:
        assert len(z.namelist())==364 and z.testzip() is None
    with zipfile.ZipFile(dest/'Cxx.zip','x',zipfile.ZIP_DEFLATED) as z:
        for k in ('Mixed','Slow'):
            for hz in [4000,8000,16000,32000]:
                f=root/'Results/Inertia'/f'N03T300-{k}-{hz}.npz'
                z.write(f,f.name)
        for f in [root/'Results/Inertia/Repeat.csv',root/'Experiments/Inertia.json',root/'Results/N03-Source/Events.csv']:
            z.write(f,f.name)
    report=(root/results/'README-RU.md').read_text(encoding='utf8').replace('../../../Figures/','')
    report+=f"""
## Архивы

В [Simulink-resolution.zip](Simulink-resolution.zip) сохранены 24 записи run.mat, параметры и выходы каждого запуска. В [Cxx.zip](Cxx.zip) собраны ранее рассчитанные ряды для сравнения, их реестр, протокол и отметки с рисунка. [Таблица повторов](Resolution-Repeat.csv) и [общий указатель](Archive-Index.csv) содержат контрольные суммы. [Изменения](Source-delta.zip) приведены относительно [предыдущего комплекта](../{prior.name}/README-RU.md). [Версии репозиториев](Versions.csv) фиксируют состояние опыта.
"""
    (dest/'README-RU.md').write_text(report,encoding='utf8')
    for link in re.findall(r'\]\(([^)]+)\)',report):
        assert (dest/link).resolve().exists(),link
    entries=[p for p in sorted(dest.rglob('*')) if p.is_file()]
    manifest=dest/'SHA256SUMS.txt'
    manifest.write_text(''.join(sha(p)+'  '+p.relative_to(dest).as_posix()+'\n' for p in entries),encoding='utf8')
    print(len(changes),len(entries),sha(manifest))
if __name__=='__main__':bundle(*map(Path,sys.argv[1:]))
