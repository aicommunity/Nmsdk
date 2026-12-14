"""Bundle the UNet profile method, the sample, validated observations and sources."""
import zipfile,shutil,csv,re
from supplement import git,sha,Path,sys
from native_profile import np,checksum,target,read_rows
from native_iteration_reload import ordered_hash

def create(dest,prior,base):
    assert not dest.exists() and prior.parent==dest.parent
    assert sha(prior/'SHA256SUMS.txt')=='4523aab997d6797ed125fdeb7058a317447f1c07a09ec8450ca2212f345cae80'
    prev={'.':'3a41c72a3b8236937e8461f4237ae9ae0fbb45b4','Rdk':'f5e8afa96584adf9af6135257545fb62802e2295',
          'Libraries/Nmsdk-PulseLib':'3e4d39b1c7901fd0e4df74fcfeb47dba5f130bfb','Bin':'2a5d7cadf27a95f41ffd7b6199f51eb9f9a8b1cc'}
    files=[];versions=[]
    for repo,parent in prev.items():
        assert git(repo,'branch','--show-current')=='work/nm-education' and not git(repo,'status','--porcelain')
        commit=git(repo,'rev-parse','HEAD')
        git(repo,'merge-base','--is-ancestor',parent,commit)
        if repo!='.':assert git('.','rev-parse','HEAD:'+repo)==commit
        versions.append([repo,parent,commit])
        for rel in git(repo,'diff','--name-only','-z',parent,commit).split(chr(0))[:-1]:
            f=Path(repo)/rel
            if repo=='.' and rel in prev:continue
            assert f.is_file()
            files.append(f)
    dest.mkdir()
    with (dest/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['repo','parent','current']);w.writerows(versions)
    with zipfile.ZipFile(dest/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.as_posix())
    with zipfile.ZipFile(dest/'Source-delta.zip') as z:
        assert all(z.read(p.as_posix())==p.read_bytes() for p in files)
    shutil.copytree(target,dest/'Profile',ignore=shutil.ignore_patterns('Full'))
    for p in files:
        if p.name.startswith('N05Profile-'):shutil.copyfile(p,dest/p.name)
    def add(z,p):
        z.write(p,p.relative_to(base).as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix=='.npz' else zipfile.ZIP_DEFLATED)
    common=['project.ini','Interface.xml','Model_00.xml','Parameters_00.xml']
    sources=['ReturnLevel.ini','ReturnTimes.ini']
    count=0
    for file,col in [('request.txt','input_sha256'),('reply.txt','repeated_sha256')]:
        p=base/'paired'/file
        assert all(sha(p)==r[col] for r in read_rows(target/'Reference.csv'))
        shutil.copyfile(p,dest/file)
    with zipfile.ZipFile(dest/'Series.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for r in read_rows(target/'Channel-Checks.csv'):
            f=base/'paired'/r['file']
            with np.load(f) as q:assert checksum(q)==r['arrays_sha256']
            add(z,f)
        for file in sorted(target.glob('*-*/Runs.csv')):
            for row in read_rows(file):
                d=base/row['Hz']/row['mode']/row['step']
                with np.load(d/'states.npz') as data:assert checksum(data)==row['arrays_sha256']
                for name,k in [('trace.tsv','trace'),('Model_00.xml','model'),('Parameters_00.xml','parameters')]:
                    assert sha(d/name)==row[k+'_sha256']
                assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines())
                for name in common+sources+['checked.json','states.npz','console.log']:add(z,d/name)
                if row['step']=='repeat':add(z,d/'trace.tsv')
                count+=1
    with zipfile.ZipFile(dest/'Reload.zip','x',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for r in read_rows(target/'Direct.csv'):
            d=base/('live'+r['save'])
            with np.load(d/'states.npz') as data:assert checksum(data)==r['arrays_sha256']
            assert sha(d/'trace.tsv')==r['trace_sha256']
            for name in common+['states.npz','trace.tsv']:add(z,d/name)
        for r in read_rows(target/'Relocated.csv'):
            d=base/'reload'/r['save']
            original=base/'32000/full-loop/repeat/trace.tsv'
            assert sha(d/'trace.tsv')==r['trace_sha256']
            assert ordered_hash(original,d/'trace.tsv')==(r['reordered_sha256'],r['original_columns_by_index'])
            for name in common+sources+['trace.tsv']:add(z,d/name)
    for p in dest.glob('*.zip'):
        with zipfile.ZipFile(p) as z:assert z.testzip() is None
    local=(dest/'Profile/README-RU.md').read_text(encoding='utf8')
    local=local.replace('[отдельном опыте на 14,5 с](Full/README-RU.md)','отдельном опыте на 14,5 с')
    local=local.replace('../../../../../Screenshots/','../').replace('../../../../../Figures/','../')
    local=local.replace('../Closure/Channels/README-RU.md','../../'+prior.name+'/README-RU.md')
    (dest/'Profile/README-RU.md').write_text(local,encoding='utf8')
    (dest/'README-RU.md').write_text(f"""# N05. Расчёт внутри шага в PulseLib

В [отчёте](Profile/README-RU.md) приведены результаты сопоставления с MATLAB. Версии исходников приведены в [Versions.csv](Versions.csv). Для воспроизведения извлеките архив Source-delta.zip в корень копии проекта после [предыдущего дополнения](../{prior.name}/README-RU.md). В нём находятся также новые описания компонентов и образец для Bin. Архив Series.zip содержит {count} наборов численных массивов с проектами, а Reload.zip содержит результаты повторных открытий. Абсолютные ссылки на файловые источники в исследовательских копиях обновляет native_iteration.py --relocate.

Версия Nmsdk {versions[0][2]}. Установщик не формировался.
""",encoding='utf8')
    for path in dest.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf8')):
            assert (path.parent/link).resolve().exists(),link
    entries=[p for p in sorted(dest.rglob('*')) if p.is_file()]
    manifest=dest/'SHA256SUMS.txt'
    manifest.write_text(''.join(sha(p)+'  '+p.relative_to(dest).as_posix()+'\n' for p in entries),encoding='utf8')
    print(len(files),count,len(entries),sha(manifest))
if __name__=='__main__':create(*[Path(p) for p in sys.argv[1:]])
