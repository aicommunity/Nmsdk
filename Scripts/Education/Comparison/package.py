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
    m=Path('.lab/mat')
    assert git(m,'rev-parse','HEAD')=='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0'
    for r in csv.DictReader((audit/'Neuron-Models-Comparison/MATLAB/Sources.csv').open(encoding='utf-8-sig')):
        f=m/r['model']
        assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
        z.write(f,f.relative_to(m).as_posix())
    for f in m.rglob('*'):
        if f.is_file() and f.name.lower() in {'readme.ru.txt','readme.md','contacts.txt','license','license.txt'}:z.write(f,f.relative_to(m).as_posix())
for f in base.glob('*.zip'):
    with zipfile.ZipFile(f) as z:assert z.testzip() is None
a=base/'SHA256SUMS.txt'
files=[p for p in base.rglob('*') if p.is_file()]
with a.open('x',encoding='utf8') as out:
    for f in sorted(files):
        h=hashlib.sha256(f.read_bytes()).hexdigest()
        out.write(h+'  '+f.relative_to(base).as_posix()+'\n')
        original=audit/f.relative_to(base)
        if original.is_file():assert hashlib.sha256(original.read_bytes()).hexdigest()==h
print(len(files),sum(f.stat().st_size for f in files))
