from pathlib import Path
import ctypes,gzip,hashlib,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
import importlib.util

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;times=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(v)for v in times]);write(out/'owner.json',dict(pid=os.getpid(),creation_filetime=str(times[0].value),executable=sys.executable))
 before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before);assert shutil.disk_usage(out).free>16*1024**3
 native=Path(q['native']);audit=Path(q['audit']);runtime=Path(q['runtime']);sdk=Path(q['sdk']);terminal=json.loads((native/'terminal.json').read_bytes());gate=json.loads((native/'gate-result.json').read_bytes());assert terminal['native_checks_passed']is True and gate['validity']=='valid'and gate['assertion_status']=='passed'and gate['inventory']['observed']==18 and gate['inventory']['expected']==18 and gate['inventory']['failed_test_ids']==[]
 spec=importlib.util.spec_from_file_location('production_closed_audit',Path(q['actor'])/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.BASE=Path('D:/Projects/TimeLearnerWorker');kernel=helper.verify_original_kernel(json.loads((native/'native-gate/process/owned-process.json').read_bytes()));write(out/'native-kernel-closure.json',kernel)
 proof=json.loads((audit/'audit.json').read_bytes());assert source_closure(sdk)==proof['source_closure'];build_spec=importlib.util.spec_from_file_location('production_sdk_inventory',sdk/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/sdk-build.py');sdk_helper=importlib.util.module_from_spec(build_spec);build_spec.loader.exec_module(sdk_helper)
 with gzip.open(audit/'runtime-files.json.gz','rb')as f:inventory=json.load(f)
 assert sdk_helper.inventory(runtime)==inventory
 files={}
 for role,root in [('native18',native),('closed-audit',audit),('full-runtime',runtime)]:
  for p in root.rglob('*'):
   assert not p.is_symlink()and not p.is_junction()
   if p.is_file():files[role+'/'+p.relative_to(root).as_posix()]=p
 loaded=json.loads((native/'native-gate/process/loaded-files.json').read_bytes())
 for row in loaded:
  p=Path(row['path']);assert file_record(p)==row;files['actual-native-loaded-bytes/'+row['sha256']]=p
 for role,path in [('native964',Path(q['native_controls'])),('audit960',Path(q['audit_controls'])),('archive981',c)]:
  for name in subprocess.check_output(['git','-C',str(path),'ls-tree','-r','--name-only','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().splitlines():assert(path/name).read_bytes()==subprocess.check_output(['git','-C',str(path),'cat-file','blob','HEAD:'+name],creationflags=subprocess.CREATE_NO_WINDOW);files['controls/'+role+'/'+name]=path/name
  p=out/(role+'.bundle');subprocess.run(['git','-C',str(path),'bundle','create',str(p),'HEAD'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);subprocess.run(['git','-C',str(path),'bundle','verify',str(p)],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);files['control-bundles/'+role+'.bundle']=p
 write(out/'source-after.json',_source_snapshot(Path(q['actor']),q['actor_commit']));assert json.loads((out/'source-after.json').read_bytes())==before;assert source_closure(sdk)==proof['source_closure']and sdk_helper.inventory(runtime)==inventory
 for name in ['owner.json','source-before.json','source-after.json','native-kernel-closure.json']:files['archive/'+name]=out/name
 size=sum(p.stat().st_size for p in files.values());assert size<2*1024**3;write(out/'archive-preflight.json',dict(members=len(files),expanded_bytes=size,maximum_expanded_bytes=2*1024**3))
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(out/'terminal.json',dict(execution='completed',validity='valid',members=len(packed['members']),expanded_bytes=size,objects={name:file_record(out/'packed'/name)for name in ['bundle.json','primary.tar.xz']},actual_native_loaded_files=len(loaded),complete_runtime_files=len(inventory),native_cases=18,original_build_accepted=False,original_build_outcome_unchanged=True,scientific_worker_admitted=False,new_Train=False,scientific_verdict=None))
except BaseException as error:write(out/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
