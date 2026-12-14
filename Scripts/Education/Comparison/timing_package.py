"""Package the compared C++ methods, measured states and six variants of the synapse."""
from supplement import git,sha,Path,sys,zipfile,csv
from synapse_timing import lab,out,read,path,sdk,old
from hashlib import sha256
import shutil,re

def bundle(dest,prior):
    assert prior.parent==dest.parent and not dest.exists()
    assert sha(prior/'SHA256SUMS.txt')=='f144a14d3af8bfbe732e3695b4a756723d1c41e04e20f3c84f008f2d5f7f47aa'
    with (prior/'Versions.csv').open(encoding='utf-8-sig') as f:
        previous={r['repo']:r['current'] for r in csv.DictReader(f)}
    assert previous['.']=='cf80427cb3fde89c8dc72e9940f67511daf87f2b' and previous[sdk.as_posix()]==old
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
    assert sdk/path in changes
    dest.mkdir()
    with (dest/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['repo','parent','current']);w.writerows(versions)
    with zipfile.ZipFile(dest/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in changes:z.write(p,p.as_posix())
    with zipfile.ZipFile(dest/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in changes)
    for p in out.glob('Timing-*'):shutil.copyfile(p,dest/p.name)
    with zipfile.ZipFile(dest/'Timing.zip','x',zipfile.ZIP_DEFLATED) as z:
        for row in read('Timing-Sources'):
            key=row['mode']
            p=sdk/path if key=='Final' else lab/key/'NPulseSynapse.cpp'
            data=p.read_bytes().replace(b'\r\n',b'\n')
            assert sha256(data).hexdigest()==row['file_sha256']
            z.writestr(f'{key}/NPulseSynapse.cpp',data)
        for row in read('Timing-Repeat'):
            for rep in ('1','2'):
                d=lab/'runs'/row['mode']/rep/row['case']
                assert sha(d/'timing.tsv')==row['both_tsv_sha256']
                assert (d/'program.sha256').read_text()==row['exe_sha256']
                for name in ['timing.tsv','program.sha256','console.log','Model_00.xml','Parameters_00.xml','project.ini','Interface.xml']:
                    z.write(d/name,(d/name).relative_to(lab).as_posix())
        for test,count in [('Test_UProperty_DirectUpdateVisibility',2),('Test_MatrixNodeTextFormat',12)]:
            p=lab/(test+'.log')
            raw=p.read_bytes()
            assert f'[  PASSED  ] {count} tests.' in raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf8')
            z.write(p,p.name)
    with zipfile.ZipFile(dest/'Timing.zip') as z:assert len(z.namelist())==260 and z.testzip() is None
    (dest/'README-RU.md').write_text(f"""# Применение параметров синапса

[Отчёт](Timing-RU.md) и [версии](Versions.csv) дополняют [предыдущий комплект](../{prior.name}/README-RU.md). В Timing.zip приведены исходные файлы шести вариантов, конфигурации, наблюдения всех 36 запусков и журналы двух наборов тестов. Исходные ряды для длинной проверки N05 хранятся в предыдущем комплекте. Архив Source-delta.zip содержит изменения рабочей копии с инструкцией в Build-and-Package-RU.md. Установщик не формировался.
""",encoding='utf8')
    for p in dest.glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            assert (p.parent/link).resolve().exists(),link
    entries=[p for p in sorted(dest.rglob('*')) if p.is_file()]
    manifest=dest/'SHA256SUMS.txt'
    manifest.write_text(''.join(sha(p)+'  '+p.relative_to(dest).as_posix()+'\n' for p in entries),encoding='utf8')
    print(len(changes),len(entries),sha(manifest))
if __name__=='__main__':bundle(*map(Path,sys.argv[1:]))
