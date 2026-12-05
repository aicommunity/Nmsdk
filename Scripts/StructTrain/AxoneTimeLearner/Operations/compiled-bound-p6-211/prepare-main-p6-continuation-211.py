import ast,hashlib,json,subprocess
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control')
root='779c11161c43afc149e91d242af9e3c5f8d666bf'
old='17aec294f463fef760c68205fdb48322ae321496'
pack=ctl/'root-211-continuation-01.pack'
assert hashlib.sha256(pack.read_bytes()).hexdigest()=='be9a83531263ae64cab413b8cd4735d97d46ed79d4c2f1ec841bf2f6ed57f565'
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
bare=ctl/'arbor-source-refresh-transport-01/root.git'
branch='work/axone_timelearner/211-compiled-bound-p6-admission'
out=ctl/'prepare-main-p6-continuation-211-01'
assert not out.exists();out.mkdir()
with (out/'stdout.log').open('wb') as stdout,(out/'stderr.log').open('wb') as stderr:
    with pack.open('rb') as stream:
        subprocess.run([git,'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,stdout=stdout,stderr=stderr,check=True)
    subprocess.run([git,'--git-dir',str(bare),'update-ref','refs/heads/'+branch,root,old],stdout=stdout,stderr=stderr,check=True)
    subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner',
        'fetch','--no-recurse-submodules','origin','refs/heads/'+branch+':refs/remotes/origin/'+branch],stdout=stdout,stderr=stderr,check=True)
raw=subprocess.check_output([git,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',root+':Scripts/StructTrain/AxoneTimeLearner/Run-Server15ContinueMainP6AfterFirstGroup.py'],creationflags=0x08000000)
ast.parse(raw)
entry=out/'Run-Server15ContinueMainP6AfterFirstGroup.py'
entry.write_bytes(raw)
(out/'result.json').write_text(json.dumps(dict(kind='axone_main_p6_continuation_transport',complete=True,
    producer_root=root,entry=str(entry),entry_sha256=hashlib.sha256(raw).hexdigest(),models_executed=False),indent=2)+'\n')
print('continuation_source_prepared')
