"""Copy verified NEU-12 records and the exact code delta into a new sibling folder."""
from supplement import Path,git,sha,zipfile,sys,csv
from campaign import root
import shutil,re

def package(dest,prior,archive):
    assert prior.parent==dest.parent and not dest.exists()
    assert sha(prior/'SHA256SUMS.txt')=='f93150590b7e92ba1b92a40cdce89b9b5090dce1efbd0267254b2560f0ed8aa4'
    with (prior/'Versions.csv').open(encoding='utf-8-sig') as f:
        previous={r['repo']:r['current'] for r in csv.DictReader(f)}
    assert previous['.']=='072c3315ef8da79f864679ab936ef03e793d26c7'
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
            if p.suffix!='.npz':changes.append(p)
    assert Path('Rdk/Core/Engine/UNet.cpp') in changes and root/'Results/NEU12/README-RU.md' in changes
    assert sha(archive)=='35686938cb7286373e92a420b77c8fc68bc42f2a711d9f1215e36bff049bd740'
    dest.mkdir()
    with (dest/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['repo','parent','current']);w.writerows(versions)
    with zipfile.ZipFile(dest/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in changes:z.write(p,p.as_posix())
    with zipfile.ZipFile(dest/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in changes)
    shutil.copyfile(archive,dest/archive.name)
    assert sha(archive)==sha(dest/ archive.name)
    with zipfile.ZipFile(dest/archive.name) as z:assert z.testzip() is None
    results=root/'Results/NEU12'
    assert len(list(results.rglob('*.npz')))==18
    for p in [f for f in results.rglob('*') if f.is_file()]+[root/'Experiments/NEU12.json',
            root/'MATLAB/Direct/Archive-NEU12.csv',root.parent/'Branch-History/Sparse-Overlay-RU.md']:
        q=dest/p.relative_to(root.parent)
        q.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p,q)
        assert sha(q)==sha(p)
    p=dest/'Neuron-Models-Comparison/Results/NEU12/README-RU.md'
    p.write_text(p.read_text(encoding='utf8').replace('[исходный опыт](../N03-Source/README-RU.md)','исходный опыт N03'),encoding='utf8')
    (dest/'README-RU.md').write_text("""# Афферентный вход и загрузка свойств UNet

[Научный отчёт](Neuron-Models-Comparison/Results/NEU12/README-RU.md) · [Ошибка загрузки свойств](Branch-History/Sparse-Overlay-RU.md)

Архив Simulink-NEU12.zip содержит сигналы CSV, данные run.mat и условия обоих запусков. В каталоге NEU12 находятся временные ряды C++ в NPZ до исправления и в Corrected после него. В Source-delta.zip находятся изменения исходников, тестов и документации относительно предыдущего комплекта Multistate-N05-History. Версии для сборки указаны в Versions.csv.
""",encoding='utf8')
    for p in dest.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            assert (p.parent/link).is_file(),link
    items=[(sha(p),p.relative_to(dest).as_posix()) for p in sorted(dest.rglob('*')) if p.is_file()]
    (dest/'SHA256SUMS.txt').write_bytes(''.join(f'{h}  {n}\n' for h,n in items).encode())
    assert all(sha(dest/n)==h for h,n in items)
    print(len(items),sha(dest/'SHA256SUMS.txt'))
if __name__=='__main__':package(*(Path(p).resolve() for p in sys.argv[1:]))
