import hashlib,io,json,os,pathlib,subprocess,sys,traceback
from contextlib import redirect_stdout
from types import SimpleNamespace
S=pathlib.Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07');K=pathlib.Path(r'C:\Projects\nmsdk-axone-control');D=pathlib.Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
root='11b4de07979ee7cf3f16d844e80a670a31b5f70a';pulse='e97098bbb2110162163e4407aaa6f45a433c2467'
os.environ['PATH']=str(pathlib.Path(git).parent)+os.pathsep+os.environ.get('PATH','')
def run(repo,*args):return subprocess.check_output([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def sha(raw):return hashlib.sha256(raw).hexdigest()
sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\e050760b')
import importlib.util
spec=importlib.util.spec_from_file_location('repair_sdk_seal',pathlib.Path(sys.path[0])/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
seal.root_identity(D,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
oldjob=json.loads((D/'Reviews/prepare-11b4de07-job-01/result.json').read_bytes())
assert oldjob['all_processes_closed'] and oldjob['returncode']==1 and not oldjob['descendants_terminated']
assert run(S,'rev-parse','HEAD').decode().strip()==root
assert run(S/'Libraries/Nmsdk-PulseLib','rev-parse','HEAD').decode().strip()==pulse
setup=D/'Setup/prepare-11b4de07-03';assert not setup.exists();setup.mkdir()
result=dict(kind='axone_server15_document_restoration',schema_version=1,root_commit=root,completed=False,models_executed=False,cpp_compiled=False,original_failure_promoted=False,producer_sha256=sha(pathlib.Path(__file__).read_bytes()),restored=[])
def flatten_private_alternates():
 modules=('', 'Rdk','Bin','Libraries/Nmsdk-PulseLib','Libraries/Nmsdk-MotionControlLib','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib')
 records=[]
 for module in modules:
  repo=S/module;name=run(repo,'rev-parse','--git-path','objects').decode().strip();store=pathlib.Path(name)
  if not store.is_absolute():store=repo/store
  store=store.resolve(strict=True);assert store.is_relative_to(S/'.git'),str(store)
  target=store/'info/alternates'
  if not target.exists():continue
  previous=target.read_bytes();ordered=[];seen=set();active=set()
  def visit(path):
   path=path.resolve(strict=True);key=str(path).casefold()
   assert path.is_relative_to(pathlib.Path(r'C:\Projects')) and not path.is_symlink() and not path.is_junction(),str(path)
   if key in seen:return
   assert key not in active,'alternate_cycle';active.add(key)
   refs=path/'info/alternates'
   if refs.exists():
    for value in refs.read_text().splitlines():
     child=pathlib.Path(value)
     if not child.is_absolute():child=path/child
     visit(child)
   active.remove(key);seen.add(key);ordered.append(path)
  for value in previous.decode().splitlines():
   child=pathlib.Path(value)
   if not child.is_absolute():child=store/child
   visit(child)
  assert all(path!=store for path in ordered)
  current=('\n'.join(path.as_posix() for path in ordered)+'\n').encode()
  target.write_bytes(current)
  records.append(dict(module=module or 'root',metadata_path=target.relative_to(S).as_posix(),previous=previous.decode(),current=current.decode(),objects_stores=len(ordered)))
 return records
try:
 result['git_alternates_flattening']=flatten_private_alternates()
 todo=[]
 for repo,ref,key in ((S,root,'root'),(S/'Libraries/Nmsdk-PulseLib',pulse,'Libraries_Nmsdk-PulseLib')):
  status=run(repo,'status','--porcelain','--untracked-files=all')
  assert status==(K/'p4-retained-sdk-180-03'/('status-'+key+'.txt')).read_bytes()
  (setup/('before-'+key+'.txt')).write_bytes(status)
  for line in status.decode().splitlines():
   if line==' M Libraries/Nmsdk-PulseLib':continue
   assert line.startswith(' D '),line
   name=line[3:]
   assert name=='AGENTS.md' or name.startswith(('Docs/','Reports/')),name
   target=(repo/name).resolve();assert target.is_relative_to(S) and not target.exists(),str(target)
   raw=run(repo,'show',ref+':'+name);assert len(raw)<=1024**2
   todo.append((target,raw,ref,name))
 assert len(todo)==49,len(todo)
 for target,raw,ref,name in todo:
  target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('xb') as stream:stream.write(raw)
  result['restored'].append(dict(workspace_path=target.relative_to(S).as_posix(),git_commit=ref,git_path=name,bytes=len(raw),sha256=sha(raw)))
 assert not run(S,'status','--porcelain','--untracked-files=all').strip()
 recursive=run(S,'submodule','status','--recursive');assert all(line.startswith(b' ') for line in recursive.splitlines())
 (setup/'recursive-submodules.txt').write_bytes(recursive)
 sys.path.insert(0,str(S))
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 closure=source_closure(S);assert closure['root']['head']==root and all(v['status']=='' for v in closure.values())
 protocol=json.loads((S/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P4-main-axone-training-v3.json').read_bytes())
 for repeat in range(2):
  for rec in protocol['source_records']:
   raw=(S/rec['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
   assert len(raw)==rec['canonical_lf_bytes'] and sha(raw)==rec['canonical_lf_sha256'],rec['workspace_path']
  assert source_closure(S)==closure
  for rec in result['restored']:
   raw=(S/rec['workspace_path']).read_bytes();assert len(raw)==rec['bytes'] and sha(raw)==rec['sha256']
 result.update(completed=True,source_closure=closure,declared_source_records_verified=len(protocol['source_records']),restored_files=len(todo),two_source_inventories_equal=True)
except Exception:result['error']=traceback.format_exc()
(setup/'initialization.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result.get(k) for k in ('completed','restored_files','declared_source_records_verified','error')}))
if not result['completed']:raise SystemExit(1)
