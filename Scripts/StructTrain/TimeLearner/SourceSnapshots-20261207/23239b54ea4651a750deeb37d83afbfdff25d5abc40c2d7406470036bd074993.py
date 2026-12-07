from pathlib import Path
import os,sys,json,subprocess,shutil
b=Path('/home/user/timelearner-refactor');s=b/'source-terminal-recognition-sdk-a1';old=b/'source-terminal-selection-sdk-a1';t=b/'git-transfers/terminal-recognition-sdk-a1'
rootsha='893b7344eb8794e5ef981eb133e669b6060e5aa3';pulsesha='c508392a8c963ceb639050d737717bff0d853b3a'
cache=Path('/home/user/.cache/nmsdk/history-20261114.git')
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',PYTHONDONTWRITEBYTECODE='1')
def git(p,*args,input=None):return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(p),*args],input=input,env=env,stderr=subprocess.PIPE,timeout=180)
assert not s.exists() and not t.exists() and shutil.disk_usage(b).free>900*1024**2
git(cache,'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git','refs/heads/codex/timelearner-physical-model-data:refs/remotes/origin/codex/timelearner-physical-model-data')
git(cache,'cat-file','-e',rootsha+'^{commit}')
t.mkdir(parents=True);git(cache,'clone','--no-checkout','--shared',str(cache),str(s))
git(s,'sparse-checkout','init','--no-cone');git(s,'sparse-checkout','set','--no-cone','--stdin',input=b'/*\n!/Docs/\n!/Reports/\n');git(s,'checkout','--detach',rootsha)
def linked_objects(donor,destination):
 objects=Path(git(donor,'rev-parse','--absolute-git-dir').decode().strip())/'objects';target=destination/'.git/objects';seen=set()
 def copy_store(store):
  store=store.resolve(strict=True);assert str(store).startswith(('/home/user/timelearner-refactor/','/home/user/.cache/nmsdk/'))
  if store in seen:return
  seen.add(store);alternate=store/'info/alternates'
  if alternate.is_file():
   for row in alternate.read_text().splitlines():
    p=Path(row);copy_store(p if p.is_absolute() else store/p)
  for p in store.rglob('*'):
   if not p.is_file() or p.is_symlink():continue
   relative=p.relative_to(store)
   if relative.parts[0]=='info':continue
   out=target/relative;out.parent.mkdir(parents=True,exist_ok=True)
   if not out.exists():os.link(p,out)
 copy_store(objects)
records=[]
for name in ('Rdk','Bin','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib'):
 donor=old/name;destination=s/name;sha=git(s,'rev-parse','HEAD:'+name).decode().strip()
 destination.mkdir(parents=True,exist_ok=True);assert not list(destination.iterdir());git(destination,'init','-q')
 if name=='Libraries/Nmsdk-PulseLib':
  assert sha==pulsesha;git(destination,'fetch','--depth=1','https://github.com/aicommunity/Nmsdk-PulseLib.git','refs/heads/codex/timelearner-physical-model-data');git(destination,'cat-file','-e',sha+'^{commit}')
 else:
  assert git(donor,'rev-parse','HEAD').decode().strip()==sha
  linked_objects(donor,destination);(destination/'.git/shallow').write_text(sha+'\n')
  for key,value in [('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true')]:git(destination,'config',key,value)
 gd=Path(git(donor,'rev-parse','--absolute-git-dir').decode().strip());sp=gd/'info/sparse-checkout';patterns=sp.read_bytes() if sp.is_file() else b'/*\n'
 git(destination,'sparse-checkout','init','--no-cone');git(destination,'sparse-checkout','set','--no-cone','--stdin',input=patterns);git(destination,'checkout','--detach',sha)
 assert not git(destination,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
 records.append(dict(path=name,commit=sha,transport='Git exact shallow fetch' if name=='Libraries/Nmsdk-PulseLib' else 'independent immutable local Git object projection'))
sys.path.insert(0,str(s));from Scripts.StructTrain.TimeLearner.runtime import source_closure
closure=source_closure(s);assert closure['root']==dict(head=rootsha,status='')
operator=sys.stdin.buffer.read(65537);assert 0<len(operator)<=65536;(t/'source-preparation.py').write_bytes(operator)
result=dict(kind='same_worker_immutable_git_code_projection',schema_version=1,source=str(s),root=rootsha,pulse=pulsesha,records=records,source_closure=closure,free_bytes=shutil.disk_usage(b).free,scientific_verdict=None)
(t/'delivery.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
