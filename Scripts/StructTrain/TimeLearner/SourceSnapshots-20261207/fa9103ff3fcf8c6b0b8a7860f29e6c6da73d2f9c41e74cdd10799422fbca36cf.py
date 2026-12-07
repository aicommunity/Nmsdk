from pathlib import Path
import importlib.util,json,os,subprocess,gzip,hashlib,sys
sys.dont_write_bytecode=True
b=Path('C:/Projects/TimeLearnerWorker')
source=b/'source-measured-count-native-win-a2'
original=b/'jobs/windows-measured-count-native-sdk-build-a2'
audit=b/'jobs/windows-measured-count-native-closed-build-audit-a1'
initial=b/'controls/measured-count-native-win-a2'
controls=b/'controls/measured-count-native114-win-a2'
attempt='windows-measured-count-native114-a2'
out=b/'jobs'/attempt
sha='17ea413eeca88c695d70d4fa900caa1b988abbb4'
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
def git(repo,*args,data=None):
 return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(repo),*args],input=data,stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
def digest(path):
 with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def raw(v):return (json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
assert not controls.exists() and not out.exists() and not (b/'requests'/attempt).exists()
assert git(source,'rev-parse','HEAD').decode().strip()==sha
profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
proof=json.loads((audit/'audit.json').read_bytes())
terminal=json.loads((audit/'terminal.json').read_bytes())
assert terminal['audit_passed'] is True and terminal['original_build_outcome_unchanged'] is True
assert proof['source_commit']==sha and proof['verified_source_files']==5138
assert proof['original_build_accepted'] is False and proof['original_execution']=='descendants_remaining'
assert proof['compiled_tests_executed'] is False and proof['scientific_worker_admitted'] is False
result=json.loads((original/'build-result.json').read_bytes())
assert result['returncode']==0 and result['execution']=='descendants_remaining'
assert result['validity']=='valid' and result['all_processes_closed'] is True
assert json.loads((original/'terminal.json').read_bytes())['build_accepted'] is False
checks=module('actual_closed_build_checks',profile/'audit-closed-build.py')
kernel=checks.verify_original_kernel(json.loads((original/'build-process/owned-process.json').read_bytes()))
task_script="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-windows-measured-count-native-closed-build-audit-a1');@{state=$t.State;last_result=$t.LastTaskResult;instances=@($t.GetInstances(0)|ForEach-Object {$_.InstanceGuid})}|ConvertTo-Json -Compress"
task=json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',task_script],timeout=30,creationflags=subprocess.CREATE_NO_WINDOW).decode('utf-8-sig'))
assert not task['instances'] and task['last_result']==0
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
assert source_closure(source)==proof['source_closure']
build_spec=json.loads((initial/'build-specification.json').read_bytes())
helper=module('actual_sdk_helpers',profile/'sdk-build.py')
runtime=Path(build_spec['runtime_root'])
with gzip.open(audit/'runtime-files.json.gz','rb') as stream:runtime_inventory=json.load(stream)
assert helper.inventory(runtime)==runtime_inventory
assert all(file_record(runtime/n)==r for n,r in proof['targets'].items())
cohort=json.loads((initial/'cohort.json').read_bytes());ids=cohort['expected_test_ids']
old=json.loads((b/'controls/terminal-physical-data8-win-a4/cohort.json').read_bytes())['expected_test_ids']
assert len(ids)==len(set(ids))==114 and len(old)==86 and set(old)<=set(ids)
added=set(ids)-set(old)
assert len(added)==28 and sum(x.startswith('NativeTerminalRecoveryExport/') for x in added)==8
assert sum(x.startswith('NativeRecoveryPackage7/') for x in added)==14
assert sum(x.startswith('NativeMeasuredCount/') for x in added)==4
assert sum(x.startswith('NativeCompositeTraining/') for x in added)==2
native=json.loads((b/'requests/windows-rejected-search-diagnostic19-a1/specification.json').read_bytes())
native.update(source_root=str(source),source_commit=sha,closed_build_audit=str(audit),runtime_root=str(runtime),
 cmake_cache=str(Path(build_spec['build_root'])/'CMakeCache.txt'),output_root=str(out),expected_test_ids=ids,
 maximum_wall_seconds=7200,worker_sha256=digest(profile/'validate-native.py'),
 audit_records={p.name:digest(p) for p in audit.iterdir() if p.is_file()},
 process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32))
assert Path(native['cmake_cache']).is_file()
controls.mkdir();git(controls,'init','-q')
for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',key,value)
(controls/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
(controls/'specification.json').write_bytes(raw(native));(controls/'cohort.json').write_bytes(raw(cohort))
(controls/'prepare.py').write_bytes(Path(__file__).read_bytes())
(controls/'artifact-readiness.json').write_bytes(raw(dict(original_build_accepted=False,original_execution='descendants_remaining',original_returncode=0,
 independent_closed_build_audit=str(audit),audit_passed=True,source_commit=sha,verified_source_files=5138,
 original_outcome_unchanged=True,compiled_tests_executed=False,scientific_worker_admitted=False,kernel=kernel,task=task)))
(controls/'SCOPE.txt').write_text('Native114 consumes the independently audited artifacts of SDK A2. Original SDK outcome remains descendants_remaining, returncode0, build_accepted=false. No successful-build view is created. All108 prior checks plus4 real NativeMeasuredCount fixtures and2 fresh N0 fixtures are retained. This is engineering verification, not scientific acceptance. The four count fixtures cover physical Classic/Branch at2k/20k with fixed single adjustable input; full Branch reverse-order control is not claimed from those4 fixtures alone.\n',encoding='utf-8')
git(controls,'add','-f','.');git(controls,'commit','-qm','Pin native114 from independently audited closed measured-count SDK artifacts')
blob=git(source,'hash-object','-w','--stdin',data=raw(native)).decode().strip()
assert blob==git(controls,'rev-parse','HEAD:specification.json').decode().strip()
prepared=dict(prepared=True,started=False,action='native',attempt=attempt,source=str(source),source_commit=sha,
 specification_blob=blob,controls=str(controls),controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),
 worker_name='validate-native.py',launch_script=str(profile/'launch-sdk-build.ps1'),kernel=kernel,
 original_build_accepted=False,original_execution='descendants_remaining',independent_closed_build_audit=str(audit),
 scientific_worker_admitted=False,expected_cpp_tests=114)
(b/'git-transfers/measured-count-native-win-a2/prepared-native.json').write_bytes(raw(prepared))
print(json.dumps(prepared))
