from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,ctypes
sys.dont_write_bytecode=True
b=Path('C:/Projects/TimeLearnerWorker');old=b/'source-portable-native-fr57';source=b/'source-structured-types-fr139';transfer=b/'git-transfers/structured-types-fr139';controls=b/'controls/structured-types-sdk-fr139';rootsha='cde0b851a3c156b3c31e6dbadc27b320de9a3884'
def raw(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
def git(repo,*args,data=None):
 r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','submodule.recurse=false','-C',str(repo),*args],input=data,capture_output=True,timeout=240,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,(args,r.stderr.decode(errors='replace'));return r.stdout
def entries(repo,sha):
 rows={}
 for line in git(repo,'ls-tree','-r','-z',sha).split(b'\0'):
  if line:
   header,name=line.split(b'\t',1);mode,kind,oid=header.decode().split();rows[name.decode()]=(mode,kind,oid)
 return rows
try:
 assert not source.exists()and not controls.exists();assert old.is_dir()
 for role,name,sha in [('root','root.bundle',rootsha),('Rdk','Rdk.bundle','26129caa576a6b727ee2d76718e9fe9b2674e811'),('Libraries/Nmsdk-PulseLib','PulseLib.bundle','5f36aebb9bfdef747c04319f3ab065be199de67c')]:
  donor=old if role=='root'else old/role;git(donor,'bundle','verify',str(transfer/name));git(donor,'fetch',str(transfer/name),'HEAD:refs/heads/codex/structured-types-fr139-import');assert git(donor,'rev-parse','refs/heads/codex/structured-types-fr139-import').decode().strip()==sha
 root_tree=entries(old,rootsha);roles={n:oid for n,(mode,kind,oid)in root_tree.items()if mode=='160000'};closure_before={};records=[]
 for role,sha in [('root',rootsha),*roles.items()]:
  donor=old if role=='root'else old/role;target=source if role=='root'else source/role;closure_before[role]=git(donor,'rev-parse','HEAD').decode().strip();assert not git(donor,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
  tree=entries(donor,sha);names=[n for n,(_,kind,_)in tree.items()if kind=='blob'and(donor/n).is_file()]
  if role=='root':names.append('Tests/Integration/Libraries/Test_Rdk_PortableXml.cpp')
  if role=='Rdk':names.extend(['Core/Serialize/UPortableXmlType.h','Core/Serialize/UPortableXmlType.cpp'])
  names=sorted(set(names));assert names and all(tree[n][1]=='blob'for n in names)
  if target.exists():assert target.is_dir()and not any(target.iterdir());target.rmdir()
  target.parent.mkdir(parents=True,exist_ok=True);git(donor,'worktree','add','--detach','--no-checkout',str(target),sha)
  git(target,'sparse-checkout','init','--no-cone');patterns=['/'+''.join(('\\'+c)if c in '\\*?[]!'else c for c in n)for n in names];git(target,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(patterns)+'\n').encode());git(target,'checkout','--detach',sha);assert not git(target,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip();records.append(dict(role=role,head=sha,physical_files=len(names)))
 sys.path.insert(0,str(source));from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
 namespace={}
 for role,sha in [('root',rootsha),*roles.items()]:
  repo=source if role=='root'else source/role;tree=entries(repo,sha)
  for folder,children,files in os.walk(repo,followlinks=False):
   children[:]=[n for n in children if n!='.git'and not(role=='root'and(Path(folder)/n).relative_to(source).as_posix()in roles)]
   for n in files:
    if n=='.git':continue
    p=Path(folder)/n;assert not p.is_symlink()and not p.is_junction();local=p.relative_to(repo).as_posix();mode,kind,oid=tree[local];data=p.read_bytes();assert kind=='blob'and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid;namespace[p.relative_to(source).as_posix()]=dict(git_mode=mode,git_blob=oid,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
 closure=source_closure(source);assert all(not r['status']for r in closure.values());profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026';spec=json.loads((b/'controls/cyclic-selection-sdk237-win-fc13/build-specification.json').read_bytes());namespace_blob=git(source,'hash-object','-w','--stdin',data=raw(namespace)).decode().strip();spec.update(source_root=str(source),source_commit=rootsha,namespace_git_blob=namespace_blob,expected_source_files=len(namespace),build_root=str(b/'build-structured-types-fr139'),runtime_root=str(b/'runtime-structured-types-fr139'),output_root=str(b/'jobs/structured-types-SDK-build-fr139'),worker_sha256=file_record(profile/'sdk-build.py')['sha256'],profile_sha256={n:file_record(profile/n)['sha256']for n in ['vcpkg.json','triplets/x64-windows-tl.cmake']});assert all(not Path(spec[k]).exists()for k in ['build_root','runtime_root','output_root']);assert file_record(Path(spec['installed_dependencies'])/'vcpkg/status')['sha256']==spec['installed_status_sha256'];spec_blob=git(source,'hash-object','-w','--stdin',data=raw(spec)).decode().strip()
 controls.mkdir();git(controls,'init','-q')
 for k,v in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false'),('gc.auto','0'),('maintenance.auto','false')]:git(controls,'config',k,v)
 (controls/'.gitattributes').write_bytes(b'* -text\n')
 for n,v in [('namespace.json',namespace),('build-specification.json',spec),('source-closure.json',closure),('git-delivery.json',records),('preregistration.json',dict(kind='timelearner_windows_portable_native_XML_SDK_build',source_closure=closure,memory_limit_bytes=4*1024**3,parallelism=1,old_source_runtime_not_updated=True,next_gate='10 portable XML/DATA tests and23 substantive archive regressions; child importer role executed by parent controls',actual_original_GCC_to_MSVC_DATA2_DATA3_and_waveform_gate_pending=True,scientific_verdict=None))]:(controls/n).write_bytes(raw(v))
 (controls/'prepare.py').write_bytes(Path(__file__).read_bytes());git(controls,'add','.gitattributes','namespace.json','build-specification.json','source-closure.json','git-delivery.json','preregistration.json','prepare.py');git(controls,'commit','-qm','Declare isolated portable native DATA Windows SDK build')
 for role,sha in closure_before.items():assert git(old if role=='root'else old/role,'rev-parse','HEAD').decode().strip()==sha
 assert git(controls,'rev-parse','HEAD:namespace.json').decode().strip()==namespace_blob and git(controls,'rev-parse','HEAD:build-specification.json').decode().strip()==spec_blob
 launch=profile/'launch-sdk-build.ps1';result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(launch),'-ToolRoot',str(source),'-ToolCommit',rootsha,'-SpecificationBlob',spec_blob,'-Attempt','structured-types-sdk-fr139'],capture_output=True,text=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW);assert result.returncode==0,result.stderr;receipt=json.loads(result.stdout);assert receipt['instance'];(controls/'dispatch.json').write_bytes(raw(receipt));print(json.dumps(dict(dispatched=True,receipt=receipt,source_closure=closure,controls=str(controls),namespace_files=len(namespace))))
except BaseException as e:
 error=dict(error=str(e),traceback=traceback.format_exc());(transfer/'preparation-failure.json').write_bytes(raw(error));print(json.dumps(error));raise
