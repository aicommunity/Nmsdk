"""Assemble the research sources only. No binary distribution or installation."""
from pathlib import Path
import csv, subprocess, hashlib, zipfile, shutil,sys
sdk=Path.cwd()
audit=sdk/'Docs/Audit'
base=Path(sys.argv[1]).resolve()
base.mkdir(parents=True,exist_ok=False)
def git(folder,*args):
    return subprocess.check_output(['git','-C',str(folder),'--no-lazy-fetch',*args]).decode().strip()
for name in ['Branch-History','Neuron-Models-Comparison','CSNM-2022']:
    shutil.copytree(audit/name,base/name)
for name in ['Numeric-Parameters-Integrity.csv','Numeric-Parameters-Integrity-RU.md']:
    shutil.copyfile(audit/name,base/name)
refs=[]
with zipfile.ZipFile(base/'Source.zip','x',zipfile.ZIP_DEFLATED) as z:
    for folder,start in [('.','939a35b4ad'),('Rdk','f0d6078d0a'),('Bin','b2b398787'),('Libraries/Nmsdk-PulseLib','0d5f11094')]:
        assert git(folder,'branch','--show-current')=='work/nm-education'
        refs.append((folder,git(folder,'rev-parse','HEAD')))
        files=git(folder,'-c','core.quotepath=false','diff','--name-only',start,'HEAD').splitlines()
        for f in files:
            path=Path(folder)/f
            if path.is_file() and not f.startswith('Docs/Audit/'):
                z.write(path,path.as_posix())
    z.writestr('Revisions.csv','folder,sha\n'+''.join(f'{a},{b}\n' for a,b in refs))
with zipfile.ZipFile(base/'NeuroMatlab-inputs.zip','x',zipfile.ZIP_DEFLATED) as z:
    m=Path('.lab/NeuroMatlab')
    assert git(m,'rev-parse','--is-shallow-repository')=='false'
    assert not git(m,'status','--porcelain')
    assert git(m,'rev-parse','HEAD')=='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0'
    for r in csv.DictReader((audit/'Neuron-Models-Comparison/MATLAB/Sources.csv').open(encoding='utf-8-sig')):
        f=m/r['model']
        assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
    for name in git(m,'-c','core.quotepath=false','ls-files','-z').split(chr(0)):
        if name:z.write(m/name,name)
    z.writestr('REVISION.txt',git(m,'rev-parse','HEAD')+'\n')
if (audit/'Neuron-Models-Comparison/MATLAB/Direct/CEUR-Repeat.csv').is_file():
    with zipfile.ZipFile(base/'NeuroMatlab-2015-inputs.zip','x',zipfile.ZIP_DEFLATED) as z:
        with (audit/'Neuron-Models-Comparison/MATLAB/Sources2015.csv').open(encoding='utf-8-sig') as file:
            files=list(csv.DictReader(file))
        assert len(files)==33
        for r in files:
            assert r['revision']=='857280b819dad25cea10af94accf8a49fbe2fa2c'
            f=Path('.lab/NeuroMatlab2015')/r['model']
            assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
            z.write(f,r['model'])
        z.writestr('REVISION.txt',files[0]['revision']+'\n')
if len(sys.argv)>2:
    # Preserve the actual Simulink output, metadata and warnings for both
    # runs. Exclude preferences, caches and copies of the input repository.
    with zipfile.ZipFile(base/'Simulink-runs.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for folder in map(Path,sys.argv[2:]):
            assert folder.is_dir() and not list(folder.glob('*/FAILED.txt'))
            for pattern in ['environment.mat','versions.csv','*/source.txt','*/original.mat',
                            '*/ports.csv','*/Paper2022.slx','*/*/run.mat','*/*/*.csv','*/*/solver.mat']:
                for path in sorted(folder.glob(pattern)):
                    # Earlier pilot of N05 was re-run with in-memory masks
                    # recorded. The selected series are in baseline1 and legacy1.
                    if folder.name=='primary1' and path.relative_to(folder).parts[0]=='016':continue
                    z.write(path,path.relative_to(folder.parent).as_posix())
            log=folder.with_suffix('.log')
            if log.is_file():z.write(log,folder.name+'.log')
for f in base.glob('*.zip'):
    with zipfile.ZipFile(f) as z:assert z.testzip() is None
a=base/'SHA256SUMS.txt'
files=[p for p in base.rglob('*') if p.is_file()]
with a.open('x',encoding='utf8') as out:
    for f in sorted(files):
        with f.open('rb') as raw:h=hashlib.file_digest(raw,'sha256').hexdigest()
        out.write(h+'  '+f.relative_to(base).as_posix()+'\n')
        original=audit/f.relative_to(base)
        if original.is_file():assert hashlib.sha256(original.read_bytes()).hexdigest()==h
print(len(files),sum(f.stat().st_size for f in files))
