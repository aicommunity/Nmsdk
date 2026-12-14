"""Add full-duration N05 observations without replacing the one-second data."""
from supplement import git,sha,Path,sys,zipfile,csv
from profile_full import dest,target,read_rows,np,checksum,grids
from campaign import root
import shutil,re

def bundle(out,prior,base,src):
    assert not out.exists() and out.parent==prior.parent
    assert sha(prior/'SHA256SUMS.txt')=='d0165b1ad4edb0ca76e4904ed6bf7f962bf6f7f9500b7f92f056bd2e8d025a9a'
    previous={r['repo']:r['current'] for r in read_rows(prior/'Versions.csv')}
    assert previous['.']=='dd23750e797968bacbbf3e9545056bcc15277d6b'
    versions=[]
    for repo,parent in previous.items():
        assert git(repo,'branch','--show-current')=='work/nm-education' and not git(repo,'status','--porcelain')
        commit=git(repo,'rev-parse','HEAD')
        git(repo,'merge-base','--is-ancestor',parent,commit)
        if repo!='.':assert git('.','rev-parse','HEAD:'+repo)==commit==parent
        versions.append([repo,parent,commit])
    files=[Path(p) for p in git('.','diff','--name-only','-z',previous['.'],'HEAD').split(chr(0)) if p]
    assert all(f.is_file() for f in files)
    out.mkdir()
    with (out/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['repo','parent','current']);w.writerows(versions)
    with zipfile.ZipFile(out/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.as_posix())
    with zipfile.ZipFile(out/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in files)
    shutil.copytree(dest,out/'Full')
    shutil.copyfile(target/'Reference.csv',out/'Reference-1s.csv')
    shutil.copyfile(root/'Figures/N05Profile-long.svg',out/'N05Profile-long.svg')
    shutil.copyfile(root/'Experiments/Figure10.json',out/'Figure10.json')
    shutil.copyfile(src/'return-bits.csv',out/'return-bits.csv')
    rows=read_rows(dest/'Runs.csv')
    assert [(int(r['Hz']),int(r['repeat'])) for r in rows]==[(h,i) for h in grids for i in (1,2)]
    with zipfile.ZipFile(out/'Series.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for r in rows:
            d=base/r['Hz']/r['repeat']
            with np.load(d/'states.npz') as data:assert checksum(data)==r['arrays_sha256']
            for name,key in [('trace.tsv','trace'),('Model_00.xml','model'),('Parameters_00.xml','parameters'),('seed.txt','seed')]:
                assert sha(d/name)==r[key+'_sha256']
            for name in ['project.ini','Interface.xml','Model_00.xml','Parameters_00.xml','ReturnLevel.ini',
                         'ReturnTimes.ini','checked.json','states.npz','seed.txt','console.log','trace.tsv']:
                z.write(d/name,(d/name).relative_to(base).as_posix(),compress_type=zipfile.ZIP_STORED if name.endswith('.npz') else zipfile.ZIP_DEFLATED)
        rec=read_rows(dest/'Reference.csv')
        for name,key in [('request.txt','input_sha256'),('reply.txt','repeated_sha256')]:
            p=base/'paired'/name
            assert {r[key] for r in rec}=={sha(p)}
            z.write(p,p.relative_to(base).as_posix())
    with zipfile.ZipFile(out/'Series.zip') as z:assert len(z.namelist())==68 and z.testzip() is None
    from native_iteration_reload import ordered_hash
    original=base/'8000/2/trace.tsv'
    with zipfile.ZipFile(out/'Reload.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for r in read_rows(dest/'Relocated.csv'):
            d=base/'reload'/r['save']
            assert sha(d/'trace.tsv')==r['trace_sha256']
            assert ordered_hash(original,d/'trace.tsv')==(r['reordered_sha256'],r['original_columns_by_index'])
            for name in ['project.ini','Interface.xml','Model_00.xml','Parameters_00.xml',
                         'ReturnLevel.ini','ReturnTimes.ini','trace.tsv']:
                z.write(d/name,(d/name).relative_to(base).as_posix())
    with zipfile.ZipFile(out/'Reload.zip') as z:assert len(z.namelist())==28 and z.testzip() is None
    local=out/'Full/README-RU.md'
    local.write_text(local.read_text(encoding='utf8').replace('../../../../../../Figures/','../')
                     .replace('../README-RU.md','../../'+prior.name+'/Profile/README-RU.md')
                     .replace('../Reference.csv','../Reference-1s.csv'),encoding='utf8')
    (out/'README-RU.md').write_text(f"""# N05. Сопоставление на интервале 14,5 с

[Отчёт и измерения](Full/README-RU.md) дополняют [первую секунду](../{prior.name}/README-RU.md). В [таблице версий](Versions.csv) указаны исходные и текущие коммиты. Архив Source-delta.zip содержит изменения относительно предыдущего комплекта. Исправленные обозначения метода и частоты для первой секунды находятся в [Reference-1s.csv](Reference-1s.csv).

В Series.zip сохранены шесть полных записей с проектами, массивы и обмен данными с двумя ядрами Article2022. В Reload.zip сохранены четыре наблюдения после переноса. Перед использованием перенесённого проекта следует обновить пути к файлам возврата командой native_iteration.py --relocate. В return-bits.csv приведены времена событий из ранее проверенных записей MATLAB. Источник настроек указан в [Figure10.json](Figure10.json). Установщик не создавался.
""",encoding='utf8')
    for p in out.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            assert (p.parent/link).resolve().exists(),link
    entries=[p for p in sorted(out.rglob('*')) if p.is_file()]
    manifest=out/'SHA256SUMS.txt'
    manifest.write_text(''.join(sha(p)+'  '+p.relative_to(out).as_posix()+'\n' for p in entries),encoding='utf8')
    print(len(files),len(entries),sha(manifest))
if __name__=='__main__':bundle(*map(Path,sys.argv[1:]))
