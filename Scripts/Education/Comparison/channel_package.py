"""Package the compared C++ methods, measured states and five variants of combined synapse channels."""
from supplement import git,sha,Path,sys,zipfile,csv
from channel_study import base as lab,read,path,sdk,source as old
from parallel_parents import out
from hashlib import sha256
import shutil,re

def bundle(dest,prior):
    assert prior.parent==dest.parent and not dest.exists()
    assert sha(prior/'SHA256SUMS.txt')=='bfa53ddc83c5ff0da5544321dc726e5cc7d4d0a1da5449d663377b02dba2ae6f'
    with (prior/'Versions.csv').open(encoding='utf-8-sig') as f:
        previous={r['repo']:r['current'] for r in csv.DictReader(f)}
    assert previous['.']=='cc4e97c877e2896bbf20b993a7687030a8da59d0' and previous[sdk.as_posix()]==old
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
    for p in out.glob('Channels-*'):shutil.copyfile(p,dest/p.name)
    report=dest/'Channels-RU.md'
    report.write_text(report.read_text(encoding='utf8').replace('](Timing-RU.md)',f'](../{prior.name}/Timing-RU.md)'),encoding='utf8')
    gui=dest/'CombinedChannels'
    gui.mkdir()
    for name in ('Model_00.xml','Parameters_00.xml','Interface.xml','project.ini'):
        shutil.copyfile(lab/'gui1'/name,gui/name)
    for name in ('scheme1','watch','window'):
        shutil.copyfile(lab/'gui1'/(name+'.png'),dest/('Channels-'+name+'.png'))
    with zipfile.ZipFile(dest/'Channels.zip','x',zipfile.ZIP_DEFLATED) as z:
        for row in read('Channels-Sources'):
            key=row['mode']
            p=sdk/path if key=='Final' else lab/key/'NPulseSynChannel.cpp'
            data=p.read_bytes().replace(b'\r\n',b'\n')
            assert sha256(data).hexdigest()==row['file_sha256']
            z.writestr(f'{key}/NPulseSynChannel.cpp',data)
        for row in read('Channels-Repeat'):
            for rep in ('1','2'):
                d=lab/'runs'/row['mode']/rep/row['case']
                assert sha(d/'timing.tsv')==row['both_tsv_sha256']
                assert (d/'program.sha256').read_text()==row['exe_sha256']
                for name in ['timing.tsv','program.sha256','console.log','Model_00.xml','Parameters_00.xml','project.ini','Interface.xml']:
                    z.write(d/name,(d/name).relative_to(lab).as_posix())
        for name,expected in [('reload',9),('networks',12),('stimulus',12),('order',8)]:
            data=sorted((lab/name).rglob('timing.tsv' if name=='reload' else 'trace.tsv'))
            assert len(data)==expected
            for record in data:
                for p in sorted(record.parent.iterdir()):
                    if p.name in ('timing.tsv','trace.tsv','console.log','save.log','Model_00.xml','Parameters_00.xml','project.ini','Interface.xml'):
                        z.write(p,p.relative_to(lab).as_posix())
        for test,count in [('Test_UProperty_DirectUpdateVisibility',2),('Test_MatrixNodeTextFormat',12)]:
            p=lab/(test+'.log')
            raw=p.read_bytes()
            assert f'[  PASSED  ] {count} tests.' in raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf8')
            z.write(p,p.name)
    with zipfile.ZipFile(dest/'Channels.zip') as z:assert len(z.namelist())==5+66*7+9*7+32*6+2 and z.testzip() is None
    (dest/'README-RU.md').write_text(f"""# Совмещённые каналы PulseLib

[Отчёт](Channels-RU.md) и [версии](Versions.csv) дополняют [предыдущий комплект](../{prior.name}/README-RU.md). В Channels.zip приведены исходные файлы пяти вариантов, 66 основных записей, девять проверок пересохранения, 32 записи двух сетей и журналы двух наборов тестов. Архив Source-delta.zip содержит изменения рабочей копии с инструкцией в Build-and-Package-RU.md. [Проект](CombinedChannels/project.ini) открывается в новой сборке. [Схема](Channels-scheme1.png) и [графики](Channels-watch.png) сняты после повторного открытия. Установщик не формировался.
""",encoding='utf8')
    for p in dest.glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            assert (p.parent/link).resolve().exists(),link
    entries=[p for p in sorted(dest.rglob('*')) if p.is_file()]
    manifest=dest/'SHA256SUMS.txt'
    manifest.write_text(''.join(sha(p)+'  '+p.relative_to(dest).as_posix()+'\n' for p in entries),encoding='utf8')
    print(len(changes),len(entries),sha(manifest))
if __name__=='__main__':bundle(*map(Path,sys.argv[1:]))
