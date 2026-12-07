from pathlib import Path
import sys,json,hashlib,subprocess,os,datetime,traceback
sys.dont_write_bytecode=True
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-cyclic-selection-sdk237-win-fc13';out=b/'transfers/runtime-execution-subset-sdk237-fm8'
log=(out/'worker.log').open('w',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
try:
 import ctypes
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;times=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(x)for x in times]);write(out/'owner.json',dict(pid=os.getpid(),creation_100ns=times[0].value,task='TimeLearner-runtime-export-fm8'))
 sys.path.insert(0,str(sdk))
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
 from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 manifest=b/'controls/classic-fresh-selection-q3-win-fg16/runtime.json';r=json.loads(manifest.read_bytes());verify_runtime(r);assert source_closure(sdk)==r['source_closure'];runtime=Path(r['executable']['path']).parent;files={};runtime_inventory={};excluded=[]
 for p in sorted(runtime.rglob('*')):
  if p.is_file():
   assert not p.is_symlink();name=p.relative_to(runtime).as_posix();record=file_record(p);runtime_inventory[name]=dict(bytes=record['size'],sha256=record['sha256'])
   if p.suffix.lower()not in ('.lib','.exp')and(p.suffix.lower()!='.exe'or p==Path(r['executable']['path'])):files['runtime/'+name]=p
   else:excluded.append(dict(path=name,bytes=record['size'],sha256=record['sha256'],reason='build_symbol_or_test_artifact_not_used_by_imported_Console'))
 assert len(runtime_inventory)==62
 for item in r['resolved_libraries']:
  path=Path(item['path']);assert path.is_relative_to(runtime)and 'runtime/'+path.relative_to(runtime).as_posix()in files
 files['compiler-origin/cl.exe']=Path(r['compiler']['path']);files['origin-runtime.json']=manifest;repos=[]
 for relative,entry in r['source_closure'].items():
  where=sdk if relative=='root'else sdk/relative
  def git(*args):return subprocess.run(['git','--no-optional-locks','-C',str(where),*args],capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
  sparse=git('sparse-checkout','list');config={}
  for key in ['core.autocrlf','core.eol','core.sparseCheckoutCone']:
   value=git('config','--get',key);config[key]=value.stdout.decode('utf-8').strip()if value.returncode==0 else None
  name='Nmsdk'if relative=='root'else'Nmsdk-Bin'if relative=='Bin'else where.name
  repos.append(dict(relative=relative,head=entry['head'],url='https://github.com/aicommunity/'+name+'.git',sparse_paths=sparse.stdout.decode('utf-8').splitlines()if sparse.returncode==0 else None,git_config=config))
 namespace={}
 for root,dirs,names in os.walk(sdk):
  dirs[:]=[d for d in dirs if d!='.git']
  for name in names:
   if name=='.git':continue
   path=Path(root)/name;assert not path.is_symlink();record=file_record(path);namespace[path.relative_to(sdk).as_posix()]=dict(bytes=record['size'],sha256=record['sha256'])
 inventory=dict(kind='timelearner_imported_Windows_execution_source_inventory',schema_version=1,origin_host='Ryzen7-5825U',origin_source=str(sdk),origin_runtime_root=str(runtime),origin_runtime_manifest=file_record(manifest),origin_source_closure=r['source_closure'],runtime_inventory=runtime_inventory,included_runtime_files=sorted(n.removeprefix('runtime/')for n in files if n.startswith('runtime/')),excluded_build_artifacts=excluded,repositories=repos,source_namespace=namespace,compiler_origin=r['compiler'],new_build_performed=False,new_native_experiment=False)
 write(out/'origin-inventory.json',inventory);files['origin-inventory.json']=out/'origin-inventory.json';files['source-recipes/export.py']=Path(__file__);packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 for name,expected in runtime_inventory.items():
  record=file_record(runtime/name);assert record['sha256']==expected['sha256']and record['size']==expected['bytes']
 assert source_closure(sdk)==r['source_closure'];result=dict(kind='timelearner_imported_Windows_execution_subset_producer',schema_version=1,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],runtime_files_included=len(files)-4,runtime_files_total=62,source_namespace_files=len(namespace),original47_resolved_dependencies_included=True,original_runtime_unchanged=True,original_source_closure_unchanged=True,new_build_performed=False,new_native_experiment=False,objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']});write(out/'result.json',result);print(json.dumps(result))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
