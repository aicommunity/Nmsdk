"""Prepare a private staging tree and a non-executable research archive. No installer."""
from pathlib import Path
import shutil, hashlib, sys, zipfile, csv, subprocess

root=Path(__file__).resolve().parents[2]
runtime=Path(sys.argv[1]).resolve()
stage=Path(sys.argv[2]).resolve()
assert stage.is_relative_to(root) and not stage.exists()
stage.mkdir(parents=True)
data=stage/'Research'
docs=data/'Docs/Audit'
docs.mkdir(parents=True)
for path in (root/'Docs/Audit').glob('Numeric-Parameters-Integrity*'):
    shutil.copy2(path,docs)
shutil.copytree(root/'Docs/Audit/CSNM-2022',docs/'CSNM-2022')
shutil.copytree(root/'Scripts/Education',data/'Scripts/Education',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for file in ['NArticleNeuron.h','Article2022.h']:
    path=Path('Libraries/Nmsdk-PulseLib/Core')/file
    (data/path.parent).mkdir(parents=True,exist_ok=True)
    shutil.copy2(root/path,data/path)
cases=Path('Bin/Configs/SpikeSamples/NM-Neurons/Article2022')
shutil.copytree(root/cases,data/cases)
for path in (root/'.lab/screens').glob('*.png'):
    (data/'GUI').mkdir(exist_ok=True)
    shutil.copy2(path,data/'GUI')
assert len(list((data/'GUI').glob('*scheme.png')))>=9
assert len(list((data/cases).glob('*/project.ini')))==9
patches=data/'patches'
patches.mkdir()
for repo,base,paths in [('Rdk','f0d6078d0',[]),('Libraries/Nmsdk-PulseLib','0d5f11094',[]),
                        ('Bin','b2b398787',[]),('.','939a35b4ad',['App/NeuroModeler'])]:
    patch=patches/((Path(repo).name or 'Nmsdk')+'.patch')
    patch.write_bytes(subprocess.check_output(['git','-C',str(root/repo),'diff','--binary',base,'--',*paths]))
    assert patch.stat().st_size>0
    subprocess.run(['git','-C',str(root/repo),'apply','--reverse','--check',str(patch)],check=True)
with (data/'SHA256SUMS.txt').open('w',encoding='utf-8') as out:
    for p in sorted(data.rglob('*')):
        if p.is_file() and p.name!='SHA256SUMS.txt':
            assert p.suffix.lower() not in ('.exe','.dll','.msi')
            out.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(data).as_posix()+'\n')
archive=shutil.make_archive(str(stage/'CSNM-2022-research'),'zip',data)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None

# Only the private staging tree contains application binaries.
dest=stage/'Bin/Platform/Win'
dest.mkdir(parents=True)
for file in ('NeuroModeler.exe','NeuroModelerConsole.exe','qt.conf'):
    shutil.copy2(runtime/file,dest/file)
for file in runtime.glob('*.dll'):
    if not file.name.lower().startswith(('gtest','gmock')):shutil.copy2(file,dest/file.name)
for folder in ('Styles','plugins'):
    shutil.copytree(runtime/folder,dest/folder)
for file in ('NeuroModeler.ini','NeuroModelerConsole.ini','ClassesDescription.xml'):
    shutil.copy2(root/'Bin/Platform/Win'/file,dest/file)
for folder in ('ClDesc','WatchPresets','Help','Styles'):
    shutil.copytree(root/'Bin'/folder,stage/'Bin'/folder)
shutil.copytree(data/cases,stage/cases)
with (stage/'runtime.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f)
    w.writerow(['path','size','sha256'])
    for p in sorted((stage/'Bin').rglob('*')):
        if p.is_file():w.writerow([p.relative_to(stage).as_posix(),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()])
print(archive)
