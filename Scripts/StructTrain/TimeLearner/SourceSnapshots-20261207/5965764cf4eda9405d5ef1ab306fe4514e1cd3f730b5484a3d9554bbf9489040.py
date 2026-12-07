from pathlib import Path
import os,sys,json,hashlib,subprocess,importlib.util,time
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-terminal-physical-data8-win-a4';sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import source_closure

def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60).decode().strip()
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def files_at(folder):
 rows={}
 for directory,children,files in os.walk(folder,followlinks=False):
  children[:]=[n for n in children if n!='.git']
  for n in (*children,*files):assert not (Path(directory)/n).is_symlink() and not (Path(directory)/n).is_junction()
  for n in files:
   p=Path(directory)/n;rows[p.relative_to(folder).as_posix()]=p
 return rows

try:
 assert source_closure(source)['root']==dict(head='de5287ca0ae54dc1de9334992bec27c527543d6e',status='')
 build=b/'jobs/windows-terminal-physical-data8-sdk-build-a4';audit=b/'jobs/windows-terminal-physical-data8-completed-build-view-a4';native=b/'jobs/windows-terminal-physical-data8-native86-a4'
 roots={'original-sdk':build,'accepted-sdk-view':audit,'original-native86':native,'sdk-controls':b/'controls/terminal-physical-data8-win-a4','native-controls':b/'controls/terminal-physical-data8-native86-win-a4','python3':b/'jobs/windows-terminal-physical-data8-python3-a4','python-controls':b/'controls/terminal-physical-data8-python3-a4','original-console-a4':b/'jobs/windows-terminal-data8-console2-a4','console-controls':b/'controls/terminal-physical-data8-console2-win-a4','recovered-console-a5':b/'jobs/windows-terminal-data8-console2-recovery-a5','recovered-console-controls':b/'controls/terminal-physical-data8-console2-recovery-win-a5'}
 assert all(p.is_dir() and not p.is_symlink() and not p.is_junction() for p in roots.values())
 assert json.loads((native/'terminal.json').read_bytes())['native_checks_passed'] is True
 assert json.loads((build/'terminal.json').read_bytes())['build_accepted'] is True
 assert json.loads((audit/'audit.json').read_bytes())['original_build_accepted'] is True
 assert json.loads((audit/'audit.json').read_bytes())['independent_rejected_build_auditor_executed'] is False
 assert json.loads((native/'native-gate/process/result.json').read_bytes())['all_processes_closed'] is True
 helper=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py';spec=importlib.util.spec_from_file_location('closed_original_kernel',helper);checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
 closures={}
 for label,folder in (('SDK',build/'build-process'),('native86',native/'native-gate/process'),('Python3',roots['python3']/'process'),('ConsoleClassic',roots['original-console-a4']/'classic/process'),('ConsoleBranch',roots['recovered-console-a5']/'branch/process')):
  p=folder/'owned-process.json';assert p.is_file(),str(p);closures[label]=checks.verify_original_kernel(json.loads(p.read_bytes()))
 tasks=[]
 for attempt in ('windows-terminal-physical-data8-sdk-build-a4','windows-terminal-physical-data8-native86-a4'):
  name='TimeLearner-'+attempt
  code="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder('\\').GetTask('"+name+"');@{name=$t.Name;instances=@($t.GetInstances(0)|ForEach-Object {$_.InstanceGuid})}|ConvertTo-Json -Compress"
  task=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20)
  assert task.returncode==0,(name,task.stderr.decode(errors='replace')[-300:]);row=json.loads(task.stdout.decode('utf-8-sig'));assert not row['instances'];tasks.append(row)
 out=b/'publications/windows-terminal-data8-positive-primary-a4';assert not out.exists();out.mkdir(parents=True);controls=out/'collection-controls';controls.mkdir()
 (controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n')
 roots_before={name:files_at(path) for name,path in roots.items()};sources={name+'/'+relative:p for name,rows in roots_before.items() for relative,p in rows.items()}
 frozen={name:{r:dict(bytes=p.stat().st_size,sha256=digest(p)) for r,p in rows.items()} for name,rows in roots_before.items()}
 total=sum(p.stat().st_size for p in sources.values());assert total<=2*1024**3 and all(p.stat().st_size<=1024**3 for p in sources.values())
 gate=json.loads((native/'gate-result.json').read_bytes());assert gate['inventory']['observed']==86 and not gate['inventory']['failed_test_ids']
 declaration=dict(kind='timelearner_closed_windows_positive_primary_collection',schema_version=1,source_roots={name:str(path) for name,path in roots.items()},source_files=len(sources),source_bytes=total,original_native_terminal=json.loads((native/'terminal.json').read_bytes()),original_native_gate=gate,original_sdk_terminal=json.loads((build/'terminal.json').read_bytes()),current_kernel_closures=closures,current_tasks=tasks,collector_source_root='de5287ca0ae54dc1de9334992bec27c527543d6e',collector_module_sha256=digest(source/'Scripts/StructTrain/TimeLearner/portable_primary.py'),original_outcomes_unchanged=True,compiled_binaries_and_build_caches_not_collected=True,scope='Complete original accepted SDK/view/native86/Python3 and original/recovered Console primary and controls, including every emitted model/trace/CSV/JUnit/process/provenance record. Runtime binaries are reproducible from recorded Git/dependency/compiler closure and are not needed to reanalyse these negative results. No source/runtime/job modified; active A5 excluded.',scientific_verdict=None)
 write(controls/'declaration.json',declaration)
 git(controls,'init','-q');git(controls,'config','user.name','TimeLearner Agent');git(controls,'config','user.email','timelearner@local');git(controls,'add','-f','.');git(controls,'commit','-qm','Declare lossless original Windows A4 complete accepted interface primary collection')
 for name,path in roots.items():
  if name.endswith('controls'):
   bundle=controls/(name+'.bundle');git(path,'bundle','create',str(bundle),'--all');sources['control-history/'+bundle.name]=bundle
 for p in controls.iterdir():
  if p.is_file() and p.suffix!='.bundle':sources['collection/'+p.name]=p
 start=time.monotonic();bundle=create_native_bundle(sources,out/'packed-primary',dictionary_bytes=32*1024**2,deduplicate_content=True)
 assert bundle['archive_bytes']<=512*1024**2
 for name,path in roots.items():assert {r:dict(bytes=p.stat().st_size,sha256=digest(p)) for r,p in files_at(path).items()}==frozen[name]
 result=dict(packed=True,source_attempt='windows-terminal-physical-data8-a4',controls_commit=git(controls,'rev-parse','HEAD'),original_native_gate=gate,current_kernel_closures=closures,current_tasks=tasks,archive=dict(path=str(out/'packed-primary/primary.tar.xz'),bytes=bundle['archive_bytes'],sha256=bundle['archive_sha256']),manifest=dict(path=str(out/'packed-primary/bundle.json'),bytes=(out/'packed-primary/bundle.json').stat().st_size,sha256=digest(out/'packed-primary/bundle.json')),members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],collection_seconds=time.monotonic()-start,original_outcomes_unchanged=True,originals_retained=True,scientific_verdict=None)
 write(out/'collection-result.json',result);print(json.dumps(result))
except Exception as error:
 print(json.dumps(dict(packed=False,error_type=type(error).__name__,reason=str(error),scientific_verdict=None)));raise SystemExit(1)
