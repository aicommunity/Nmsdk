from pathlib import Path
import importlib.util,json,os,subprocess,gzip,hashlib,shutil
base=Path('C:/Projects/TimeLearnerWorker')
source=base/'source-measured-count-native-win-a2'
original=base/'jobs/windows-measured-count-native-sdk-build-a2'
initial=base/'controls/measured-count-native-win-a2'
view=base/'jobs/windows-measured-count-native-completed-build-view-a2'
controls=base/'controls/measured-count-native114-win-a2'
attempt='windows-measured-count-native114-a2'
out=base/'jobs'/attempt
sha='17ea413eeca88c695d70d4fa900caa1b988abbb4'
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
def git(repo,*args,data=None):
 return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(repo),*args],input=data,
     stderr=subprocess.PIPE,timeout=60,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
def digest(path):
 with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def raw(v):return (json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
assert all(not p.exists() for p in (view,controls,out))
assert git(source,'rev-parse','HEAD').decode().strip()==sha
profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
spec=json.loads((initial/'build-specification.json').read_bytes())
terminal=json.loads((original/'terminal.json').read_bytes())
result=json.loads((original/'build-result.json').read_bytes())
assert terminal['build_accepted'] is True and result['execution']=='completed'
assert result['returncode']==0 and result['validity']=='valid' and result['all_processes_closed'] is True
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
checks=module('positive_sdk_kernel_checks',profile/'audit-closed-build.py')
kernel=checks.verify_original_kernel(json.loads((original/'build-process/owned-process.json').read_bytes()))
helper=module('successful_original_sdk_helpers',profile/'sdk-build.py')
assert digest(profile/'sdk-build.py')==spec['worker_sha256']
assert (profile/'sdk-build.py').read_bytes()==(original/'producer.py').read_bytes()
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
closure=source_closure(source)
assert closure==json.loads((original/'source-before.json').read_bytes())
assert closure['Rdk']['head']=='561986e9f336ee5914e2d119de90b005e06f3639'
with gzip.open(original/'dependencies-before.json.gz','rb') as stream:before=json.load(stream)
with gzip.open(original/'dependencies-after.json.gz','rb') as stream:after=json.load(stream)
assert before==after
with gzip.open(original/'runtime-files.json.gz','rb') as stream:runtime_files=json.load(stream)
runtime=Path(spec['runtime_root']);assert helper.inventory(runtime)==runtime_files
targets={name:file_record(runtime/name) for name in ('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe')}
original_records={p.relative_to(original).as_posix():digest(p) for p in original.rglob('*') if p.is_file()}
assert spec['expected_source_files']==5138 and spec['source_commit']==sha
view.mkdir()
proof=dict(kind='timelearner_successful_sdk_build_artifact_view',schema_version=1,
 source_commit=sha,source_closure=closure,compiled_tests_executed=False,
 original_build_accepted=True,original_execution='completed',original_build_output=str(original),
 independent_rejected_build_auditor_executed=False,targets=targets,
 verified_source_files=5138,dependency_files=len(after),runtime_files=len(runtime_files),
 original_records=original_records,kernel=kernel,scientific_worker_admitted=False,scientific_verdict=None)
(view/'audit.json').write_bytes(raw(proof))
(view/'terminal.json').write_bytes(raw(dict(audit_passed=True,
 kind='timelearner_successful_sdk_build_artifact_view',derived_from_accepted_sdk=True,
 independent_audit_execution_claimed=False,compiled_tests_executed=False,scientific_verdict=None)))
shutil.copyfile(original/'runtime-files.json.gz',view/'runtime-files.json.gz')
(view/'prepare.py').write_bytes(Path(__file__).read_bytes())
cohort=json.loads((initial/'cohort.json').read_bytes());ids=cohort['expected_test_ids']
old=json.loads((base/'controls/terminal-physical-data8-win-a4/cohort.json').read_bytes())['expected_test_ids']
assert len(ids)==len(set(ids))==114 and len(old)==86 and set(old)<=set(ids)
added=set(ids)-set(old)
assert len(added)==28 and sum(x.startswith('NativeTerminalRecoveryExport/') for x in added)==8
assert sum(x.startswith('NativeRecoveryPackage7/') for x in added)==14
assert sum(x.startswith('NativeMeasuredCount/') for x in added)==4
assert sum(x.startswith('NativeCompositeTraining/') for x in added)==2
native=json.loads((base/'requests/windows-rejected-search-diagnostic19-a1/specification.json').read_bytes())
native.update(source_root=str(source),source_commit=sha,closed_build_audit=str(view),
 runtime_root=str(runtime),cmake_cache=str(Path(spec['build_root'])/'CMakeCache.txt'),output_root=str(out),
 expected_test_ids=ids,maximum_wall_seconds=7200,worker_sha256=digest(profile/'validate-native.py'),
 audit_records={p.name:digest(p) for p in view.iterdir() if p.is_file()},
 process_limits=dict(memory_bytes=8*1024**3,maximum_processes=32))
controls.mkdir();git(controls,'init','-q')
for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',key,value)
(controls/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
(controls/'specification.json').write_bytes(raw(native));(controls/'cohort.json').write_bytes(raw(cohort))
(controls/'successful-build-view.json').write_bytes(raw(proof))
(controls/'prepare.py').write_bytes(Path(__file__).read_bytes())
(controls/'SCOPE.txt').write_text('Native114 from genuinely accepted completed measured-count SDK A2, root17ea413. All108 previous checks retained, plus4 real NativeMeasuredCount topology/frequency fixtures and2 existing fresh N0 capture/final checks. The rejected A1 compilation and original process status remain unchanged. No negative-build auditor relabels an outcome. Native tests use the unchanged production schema4 gate, worker and owned Windows backend.\n',encoding='utf-8')
git(controls,'add','-f','.');git(controls,'commit','-qm','Pin native114 from accepted completed measured-count SDK A2')
blob=git(source,'hash-object','-w','--stdin',data=raw(native)).decode().strip()
assert blob==git(controls,'rev-parse','HEAD:specification.json').decode().strip()
prepared=dict(prepared=True,started=False,action='native',attempt=attempt,source=str(source),source_commit=sha,
 specification_blob=blob,controls=str(controls),controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),
 worker_name='validate-native.py',launch_script=str(profile/'launch-sdk-build.ps1'),kernel=kernel,
 original_build_accepted=True,original_execution='completed',successful_build_view=str(view),
 independent_rejected_build_auditor_executed=False,scientific_worker_admitted=False,expected_cpp_tests=114)
(base/'git-transfers/measured-count-native-win-a2/prepared-native.json').write_bytes(raw(prepared))
print(json.dumps(prepared))
