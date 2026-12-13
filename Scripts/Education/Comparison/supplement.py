"""Create a small versioned supplement to a verified research bundle."""
from pathlib import Path
import hashlib,subprocess,sys,zipfile,io,csv
def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def git(repo,*args):
    return subprocess.check_output(['git','-C',repo,'--no-lazy-fetch','-c','core.quotepath=false',*args]).decode().strip()
def write(parent,target):
    assert parent.is_dir() and parent.parent==target.parent and not target.exists()
    with zipfile.ZipFile(parent/'Source.zip') as archive:
        before={r['folder']:r['sha'] for r in csv.DictReader(io.StringIO(archive.read('Revisions.csv').decode()))}
    assert before['.']=='d572b25cd517c25daa85eff61b926d3e5ee8bffb'
    revised=[];changes=[];sources=[]
    for repo,ref in before.items():
        assert git(repo,'branch','--show-current')=='work/nm-education' and not git(repo,'status','--porcelain')
        revision=git(repo,'rev-parse','HEAD')
        git(repo,'merge-base','--is-ancestor',ref,revision)
        revised.append([repo,ref,revision])
        for path in git(repo,'diff','--name-only','-z',ref,revision).split(chr(0)):
            if not path:continue
            f=Path(repo)/path
            if f.is_dir():
                assert f.as_posix() in before
                continue
            assert f.is_file()
            if f.is_relative_to('Docs/Audit'):changes.append(f)
            else:sources.append(f)
    target.mkdir()
    with zipfile.ZipFile(target/'Source-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for f in sources:z.write(f,f.as_posix())
    with zipfile.ZipFile(target/'Source-delta.zip') as z:
        assert all(z.read(f.as_posix())==f.read_bytes() for f in sources)
    with zipfile.ZipFile(target/'Reports-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for f in changes:z.write(f,f.relative_to('Docs/Audit').as_posix())
    with zipfile.ZipFile(target/'Reports-delta.zip') as z:
        assert all(z.read(f.relative_to('Docs/Audit').as_posix())==f.read_bytes() for f in changes)
    reading=[p for p in changes if p.name.startswith('Cable-')]
    reading.append(Path('Docs/Audit/Branch-History/Array-Full-Profile.csv'))
    for f in reading:
        dest=target/f.relative_to('Docs/Audit')
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(f.read_bytes())
        assert sha(dest)==sha(f)
    with (target/'Versions.csv').open('x',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['repo','parent','current'])
        writer.writerows(revised)
    link='../'+parent.name+'/'
    lines=['# Дополнение к исследованию NeuroModeler',
           'Основной комплект с экспериментами MATLAB и исходными рядами находится в [соседнем каталоге]('+link+'Neuron-Models-Comparison/README-RU.md).',
           'В этом дополнении приведены [проверка сборки кабельной модели](Branch-History/Cable-RU.md), таблицы и изменённые после основной проверки файлы. Архив Reports-delta.zip включает также обновлённые сводные документы. Для просмотра их вместе с прежними данными распакуйте архив в отдельную копию основного комплекта. Контрольные суммы исходного комплекта относятся к исходным версиям файлов.',
           'Архив Source-delta.zip содержит изменившиеся исходники с путями от корня Nmsdk. Полные версии каждого репозитория указаны в [Versions.csv](Versions.csv).',
           'SHA-256 основного списка файлов — '+sha(parent/'SHA256SUMS.txt')+'.']
    (target/'README-RU.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')
    manifest=target/'SHA256SUMS.txt'
    with manifest.open('x',encoding='utf8') as stream:
        for f in sorted(target.rglob('*')):
            if f.is_file() and f!=manifest:stream.write(sha(f)+'  '+f.relative_to(target).as_posix()+'\n')
    for line in manifest.read_text(encoding='utf8').splitlines():
        h,name=line.split('  ',1)
        assert sha(target/name)==h
    print(len(changes),'reports,',len(sources),'sources,',len(revised),'revisions')

if __name__=='__main__':write(*[Path(p).resolve() for p in sys.argv[1:]])
