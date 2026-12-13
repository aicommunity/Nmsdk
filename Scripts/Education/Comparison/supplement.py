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
    if any(f.name=='Ini-RU.md' for f in changes):
        # Only the small audited header snapshots and test translation units.
        local=Path('.lab')
        inputs=list((local/'ini-history').glob('*/UIniFile.h'))
        for ext in ['*.cpp','*.h']:
            inputs.extend(p for p in (local/'vec-audit').glob(ext) if p.stem!='candidate')
        assert len(inputs)==12
        with zipfile.ZipFile(target/'History-Cases.zip','x',zipfile.ZIP_DEFLATED) as z:
            for p in inputs:z.write(p,p.relative_to(local).as_posix())
        with zipfile.ZipFile(target/'History-Cases.zip') as z:
            assert all(z.read(p.relative_to(local).as_posix())==p.read_bytes() for p in inputs)
    with zipfile.ZipFile(target/'Reports-delta.zip','x',zipfile.ZIP_DEFLATED) as z:
        for f in changes:z.write(f,f.relative_to('Docs/Audit').as_posix())
    with zipfile.ZipFile(target/'Reports-delta.zip') as z:
        assert all(z.read(f.relative_to('Docs/Audit').as_posix())==f.read_bytes() for f in changes)
    reading=[p for p in changes if p.name.startswith(('Cable-','Ini-','Vector-','Build-References','Context-Links'))]
    reading.append(Path('Docs/Audit/Branch-History/Array-Full-Profile.csv'))
    reading.extend(p for p in changes if p.name in ('Build-and-Package-RU.md','Compatibility.csv','Comparison-Index.csv','Plan-Status-RU.md'))
    for src in ('Results/N01-Nonlinear/Comparison.csv','Results/N01-Nonlinear/Comparison-Tight.csv',
                'Results/Inertia/Comparison.csv','Results/Midpoint/Comparison.csv'):
        reading.append(Path('Docs/Audit/Neuron-Models-Comparison')/src)
    coupled=Path('Docs/Audit/Neuron-Models-Comparison/Results/2015/Frame/Coupled')
    reading.extend(p for p in changes if p.parent==coupled or p.name=='N05-Coupled.svg')
    reading.extend(p for p in changes if p.name.startswith(('Conductance-','Precision-','Open35-','Archive-Index')))
    reading.extend(p for p in changes if p.parent in (coupled/'Open35',coupled.parent/'NativeEdges') or p.name in ('N05-Open35.svg','N05-Precision.svg','N05-NativeReturn.svg'))
    reading.extend(p for p in changes if p.name.startswith('N05Edges-') and p.suffix=='.png')
    for f in dict.fromkeys(reading):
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
    if (coupled/'README-RU.md') in reading:
        lines.insert(2,'[Две связанные клетки N05](Neuron-Models-Comparison/Results/2015/Frame/Coupled/README-RU.md) рассчитаны с учётом времени обоих фронтов. Здесь же повторены материалы дополнения по кабельным каналам. Для сборки достаточно основного комплекта и этого дополнения.')
    if (coupled/'Precision.csv') in reading:
        base=Path('.lab/mw/n05precision')
        signed=Path('Docs/Audit/Neuron-Models-Comparison/MATLAB/Direct/Precision-Repeat.csv')
        with signed.open(encoding='utf-8-sig') as file:
            entries=list(csv.DictReader(file))
        assert len(entries)==24 and len(list(base.glob('*/*/run.mat')))==8
        for r in entries:
            model,mode=r['series'].removesuffix('-0-tol9').split('-',1)
            for i in [1,2]:
                path=base/model/(mode+'_0_'+str(i))/(r['signal']+'.csv')
                assert sha(path)==r['first_sha256']==r['second_sha256']
        with zipfile.ZipFile(target/'Simulink-precision.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for pattern in ['environment.mat','versions.csv','*/source.txt','*/original.mat',
                            '*/ports.csv','*/*/run.mat','*/*/*.csv','*/*/solver.mat']:
                for p in sorted(base.glob(pattern)):z.write(p,p.relative_to(base.parent).as_posix())
            z.write(base.with_suffix('.log'),'n05precision.log')
        with zipfile.ZipFile(target/'Simulink-precision.zip') as z:assert z.testzip() is None
        lines.append('Исходные файлы восьми дополнительных запусков MATLAB при RelTol = 10⁻⁹ хранятся в Simulink-precision.zip. Полные численные данные отдельных портов также входят в Reports-delta.zip.')
    if (coupled/'UNet.csv') in reading:
        with (coupled/'UNet.csv').open(encoding='utf-8-sig') as file:
            runs=list(csv.DictReader(file))
        ref={(r['group'],r['Hz'],r['cuts']):r['data_sha256'] for r in runs}
        assert len(ref)==12 and len(runs)==48
        assert all(ref[r['group'],r['Hz'],r['cuts']]==r['data_sha256'] for r in runs)
        from inertia import checksum
        import numpy as np
        with zipfile.ZipFile(target/'UNet-precision.zip','x',zipfile.ZIP_DEFLATED) as z:
            for (name,hz,flag),expected in ref.items():
                f=Path('.lab/cut-unet')/name
                src=f/(hz+'-'+flag+'-1')/'signals.npz'
                with np.load(src) as data:assert checksum(data)==expected
                target_dir=name+'/'+hz+'-'+flag+'/'
                z.write(src,target_dir+src.name)
                for key in ['Model_00.xml','Parameters_00.xml','Interface.xml','project.ini']:
                    z.write(f/(hz+'-'+flag+'-2')/key,target_dir+key)
        with zipfile.ZipFile(target/'UNet-precision.zip') as z:assert z.testzip() is None
        lines.append('UNet-precision.zip содержит 12 настроек пар нейронов, исходные проекты второго запуска и проверенные численные массивы первого запуска. Имена каталогов содержат частоту и флаг уточнения проводимости.')
    if (coupled/'Open35/README-RU.md') in reading:
        from open_bundle import extend
        extend(target,Path('Docs/Audit/Neuron-Models-Comparison'))
        from matlab_archive import index
        index(parent,target)
        lines.append('В [указателе сравнений](Neuron-Models-Comparison/Comparison-Index.csv) приведены отдельные итоги по частотам и методам расчёта. Номера строк относятся к таблицам из столбца table относительно каталога Neuron-Models-Comparison. Первая строка содержит заголовки. [Настройки моделей](Neuron-Models-Comparison/Compatibility.csv).')
        lines.append('В [сопоставлении стандартного потока C++](Branch-History/Vector-RU.md) использованы исходные тесты из параллельной ветки. Для повторения без базы истории распакуйте History-Cases.zip в чистый каталог .lab в копии Nmsdk. Этапы извлечения заголовков ini_history.py --prepare и vector_audit.py при этом пропускаются. В конце теста INI вызовите ini_history.py .lab/ini-history --results-only.')
        lines.append('Архив UNet-iterations.zip содержит все проходы проверки возврата без задержки. Перед открытием извлечённой копии используйте native_iteration.py --relocate по инструкции в [описании сборки](Neuron-Models-Comparison/Build-and-Package-RU.md). [История чтения INI](Branch-History/Ini-RU.md).')
        lines.insert(1,'[Опыты при периоде 35 мс](Neuron-Models-Comparison/Results/2015/Frame/Coupled/Open35/README-RU.md) и [новый синапс PulseLib](Neuron-Models-Comparison/Results/2015/Frame/NativeEdges/README-RU.md) дополняют предшествующие измерения. В Simulink-open35.zip включены оба запуска с допуском 10⁻¹¹. В Open35.zip сохранены исходные ряды расчётных клеток, в UNet-edges.zip проекты, сигналы и повторные сохранения.')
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
