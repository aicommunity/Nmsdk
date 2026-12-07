from pathlib import Path
import ctypes as C,datetime,json,os,subprocess,sys,traceback
from ctypes import wintypes as W
sys.dont_write_bytecode=True
b=Path('C:/Projects/TimeLearnerWorker');tool=b/'source-windows-training-resources-fg7';sys.path.insert(0,str(tool));out=b/'readbacks/windows-cyclic-sdk237-complete-primary-fg21'
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
 k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenJobObjectW;op.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];op.restype=W.HANDLE
 def absent(name):
  h=op(4,False,name);err=C.get_last_error();assert not h and err==2,(name,err);return dict(job_name=name,actual_kernel_job_absent=True)
 native=b/'jobs/windows-cyclic-sdk237-native237-ff20';purpose=b/'jobs/windows-cyclic-sdk237-purpose8-fg9';consumer=b/'readbacks/windows-purpose-consumer16-fg19';closure=[];loaded={};captures=[]
 for root,total in [(native,237),(purpose,8)]:
  assert load(root/'terminal.json')['native_checks_passed']is True;su=load(root/'suite-results.json');assert su['complete']and su['expected_cpp_cases']==total and sum(x['result']['inventory']['observed']for x in su['partitions'])==total
  for partition in su['partitions']:
   d=root/partition['name']/'native-gate/process';r=load(d/'result.json');assert r['all_processes_closed']and r['returncode']==0 and r['runtime_provenance']=='loaded_files_captured';closure.append(dict(group=partition['name'],result=file_record(d/'result.json'),**absent(r['job_name'])));captures.append(d/'loaded-files.json')
 cr=load(consumer/'process-result.json');assert load(consumer/'terminal.json')['checked']['executed_tests']==16 and cr['all_processes_closed']and cr['returncode']==0;closure.append(dict(group='purpose-consumer16',result=file_record(consumer/'process-result.json'),**absent(cr['job_name'])));captures.append(consumer/'process/loaded-files.json')
 old=load(b/'readbacks/windows-purpose-consumer16-fg18/process-result.json');assert old['child_resumed']is False;closure.append(dict(group='unstarted-consumer-fg18',**absent(old['job_name'])))
 build=b/'jobs/windows-cyclic-selection-sdk237-build-fc13';br=load(build/'process/result.json')if(build/'process/result.json').is_file()else load(build/'build-result.json');assert br['all_processes_closed']and br['returncode']==0;closure.append(dict(group='build',**absent(br['job_name'])))
 ps="$s=New-Object -ComObject Schedule.Service;$s.Connect();$a=@();foreach($t in $s.GetFolder('\\').GetTasks(0)){if($t.Name -like 'TimeLearner-windows-cyclic-sdk237-*' -or $t.Name -eq 'TimeLearner-windows-cyclic-selection-sdk237-build-fc13'){$a+=@{name=$t.Name;state=$t.State;last_result=$t.LastTaskResult;instances=@($t.GetInstances(0)).Count}}};$a|ConvertTo-Json -Compress";p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW);assert p.returncode==0;tasks=json.loads(p.stdout.decode('utf-8-sig'));assert all(t['instances']==0 for t in tasks)
 roots={'sdk-build':build,'closed-build-audit':b/'jobs/windows-cyclic-sdk237-closed-build-audit-ff14','native237':native,'native-purpose8':purpose,'python-purpose16':consumer,'python-resources6':b/'readbacks/windows-training-resources6-fg7','source-recipes':b/'readbacks/windows-admission-source-recipes-fg20','preserved-consumer-preparation-failure':b/'readbacks/windows-purpose-consumer16-fg18','cache-reconciliation':b/'readbacks/windows-sdk237-source-cache-reconciliation-ff13','native-suite-unit10':b/'readbacks/windows-native-suite-preparation-ff17'}
 for where in (b/'jobs').iterdir():
  if where.is_dir()and where.name.startswith('windows-cyclic-sdk237-')and where not in roots.values():roots['other-closed-job/'+where.name]=where
 for name in ['cyclic-selection-sdk237-win-fc13','windows-cyclic-sdk237-closed-build-audit-ff14','windows-cyclic-sdk237-native237-ff17','windows-cyclic-sdk237-native237-ff20','windows-cyclic-sdk237-purpose8-fg9','classic-fresh-selection-q3-win-fg16']:roots['controls/'+name]=b/'controls'/name
 for name in ['windows-healthy-build-outcome-and-audit-ff9']:
  path=b/'readbacks'/name
  if path.is_dir():roots['preserved-preparation/'+name]=path
 sources={}
 for prefix,where in roots.items():
  assert where.is_dir(),str(where)
  for p in where.rglob('*'):
   relative=p.relative_to(where)
   if '.git'in relative.parts:continue
   assert not p.is_symlink()and not p.is_junction(),str(p)
   if p.is_file():assert p.resolve().is_relative_to(where.resolve());sources[prefix+'/'+relative.as_posix()]=p
 for path in captures:
  for rec in json.loads(path.read_bytes()):
   key=str(Path(rec['path']).resolve()).casefold();assert key not in loaded or loaded[key]==rec;loaded[key]=rec
 for rec in loaded.values():
  assert file_record(Path(rec['path']))==rec;logical='loaded-files/'+rec['sha256']+'.bin';sources.setdefault(logical,Path(rec['path']))
 console=load(b/'jobs/windows-cyclic-sdk237-closed-build-audit-ff14/audit.json')['targets']['NeuroModelerConsole.exe'];assert file_record(Path(console['path']))==console;sources['declared-console/'+console['sha256']+'.exe']=Path(console['path'])
 assert not out.exists();out.mkdir();binding=dict(kind='timelearner_windows_complete_sdk237_primary_bindings',schema_version=1,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root='e6ed1b43c96e0ff69492ce19ba6106013188ca27',PulseLib='446e17ea4e900cae63db9158f34e85d7992046ab',script_root='d2287267563119e3d99fd5c932ca2a3a1cca5df9',compiled_native_cases=245,declared_original_cohort=237,additional_purpose_cases=8,actual_purpose_consumer_cases=16,resource_declaration_cases=6,closed_groups=closure,closed_tasks=tasks,loaded_file_records=list(loaded.values()),loaded_capture_paths=[str(p)for p in captures],actual_loaded_bytes_included=True,declared_console=console,full_build_toolchain_installation_included=False,scientific_training_performed=False,scientific_verdict=None);write(out/'closed-inputs-and-loaded-bindings.json',binding);sources['closed-inputs-and-loaded-bindings.json']=out/'closed-inputs-and-loaded-bindings.json';total=sum(p.stat().st_size for p in sources.values());assert total<2*1024**3,total;bundle=create_native_bundle(sources,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 for rec in loaded.values():assert file_record(Path(rec['path']))==rec
 result=dict(kind='timelearner_windows_complete_sdk237_primary_archive',schema_version=1,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},loaded_unique_paths=len(loaded),compiled_cases=245,Python_purpose_cases=16,Python_resource_cases=6,original_237_cohort_complete=True,independent_restoration_pending=True,scientific_verdict=None);write(out/'source-result.json',result);print(json.dumps(result))
except BaseException as e:
 error=dict(operation_error=str(e),traceback=traceback.format_exc());print(json.dumps(error))
 if out.exists()and not(out/'pack-failure.json').exists():write(out/'pack-failure.json',error)