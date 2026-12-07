
from pathlib import Path
import ctypes,datetime,gzip,hashlib,importlib.util,json,os,shutil,subprocess,sys,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('C:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A));O=B/'jobs'/q['job_id'];assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,build_flags,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerBuildAudit-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=64;limits.job_memory=4*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(O/'limits.json',api.limits(whole));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(O/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 before=_source_snapshot(A,q['actor_commit']);old=B/'jobs/win14-sdk-tl0d-prepare-20261130';build=B/'jobs/sdk-tl0d-build-20261130';begun=time.monotonic();previous=load(old/'owner.json');assert previous==q['previous_owner']
 write(O/'waiting-for-original.json',dict(previous_owner=previous,new_scientific_models=False))
 while live(api,k,previous):
  assert time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists();assert shutil.disk_usage(B).free>=32*1024**3;time.sleep(5)
 original=load(old/'terminal.json');assert original['execution']=='completed'and original['build_accepted']and not original['scientific_worker_admitted'];assert load(build/'terminal.json')['build_accepted'];z=load(build/'build-result.json');assert z['execution']=='completed'and z['all_processes_closed']and z['returncode']==0
 specfile=B/'requests/sdk-tl0d-build-20261130/specification.json';assert file_record(specfile)['sha256']==q['original_specification_sha256'];original_spec=load(specfile);S=Path(original_spec['source_root']);R=Path(original_spec['runtime_root']);assert original_spec['source_commit']==q['source_commit'];assert source_closure(S)==load(build/'source-before.json');profile=S/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
 control=B/'requests'/q['job_id'];assert not control.exists();control.mkdir();(control/'.gitattributes').write_text('* -text\n');out=O/'audit'
 names=['specification.json','terminal.json','build-result.json','build-process/owned-process.json','source-before.json','tools-before.json','dependencies-before.json.gz','dependencies-after.json.gz','runtime-files.json.gz','CMakeCache.txt','commands.json']
 targets={n:file_record(R/n)['sha256']for n in ['NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe','Test_PulseLib_CandidateWindowPolicy.exe']}
 spec=dict(kind='timelearner_closed_windows_build_audit',schema_version=2,worker_root=str(B),source_root=str(S),source_commit=original_spec['source_commit'],original_build_output=str(build),runtime_root=str(R),output_root=str(out),installed_dependencies=original_spec['installed_dependencies'],dependency_layout=original_spec['dependency_layout'],worker_sha256=file_record(profile/'audit-closed-build.py')['sha256'],namespace_git_blob=original_spec['namespace_git_blob'],expected_source_files=original_spec['expected_source_files'],original_records={n:file_record(build/n)['sha256']for n in names},expected_targets=targets)
 write(control/'specification.json',spec)
 for args in [['git','init','-q',str(control)],['git','-C',str(control),'add','.'],['git','-C',str(control),'commit','-qm','Verify closed immutable SDK0d build on Windows14 before native admission']]:
  z=subprocess.run(args,capture_output=True,timeout=60);assert z.returncode==0,z.stderr.decode(errors='replace')
 write(O/'prepared-audit.json',dict(specification=file_record(control/'specification.json'),control_commit=subprocess.check_output(['git','-C',str(control),'rev-parse','HEAD'],text=True).strip(),scientific_worker_admitted=False))
 with (O/'audit-stdout.log').open('xb')as stdout,(O/'audit-stderr.log').open('xb')as stderr:
  z=subprocess.run([sys.executable,'-B','-X','utf8',str(profile/'audit-closed-build.py'),'--specification',str(control/'specification.json'),'--worker-root',str(B)],stdout=stdout,stderr=stderr,timeout=2000,creationflags=0x08000000)
 assert z.returncode==0 and load(out/'terminal.json')['audit_passed'];proof=load(out/'audit.json');assert proof['source_commit']==q['source_commit']and proof['compiled_tests_executed']is False;assert source_closure(S)==proof['source_closure']
 with gzip.open(out/'runtime-files.json.gz','rb')as f:inventory=json.load(f)
 sys.path.insert(0,str(S))
 # Import the native backend from the exact checked analysis source; never use build-runtime.json as Console.
 import Scripts.StructTrain.TimeLearner.windows_process as backend
 backend_record=file_record(Path(backend.__file__));flags=build_flags(B/'build-tl0d-20261130/CMakeCache.txt');flags.update(role='actual_Windows14_Console_CLI_admission',windows_backend_sha256=backend_record['sha256'])
 runtime=dict(schema_version=2,windows_source_root=str(S),source_closure=proof['source_closure'],executable=file_record(R/'NeuroModelerConsole.exe'),app_ini=file_record(R/'NeuroModelerConsole.ini'),compiler=file_record(Path(flags['CMAKE_CXX_COMPILER'])),build_flags=flags,resolved_libraries=[file_record(R/n)for n in sorted(inventory)if n.lower().endswith('.dll')],loaded_process_files=None,windows_backend=backend_record,loader_environment={n:os.environ.get(n)for n in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']})
 assert runtime['executable']['sha256']==targets['NeuroModelerConsole.exe'];runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(O/'Console-runtime.json',runtime)
 cli=inspect_native_cli(runtime,['preflight','train','physical-model-export','physical-model-evaluate'],require_file_source=True,evidence_output=O/'Console-CLI');write(O/'Console-CLI.json',cli)
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'actor-after.json',before);assert source_closure(S)==proof['source_closure']
 write(O/'terminal.json',dict(execution='completed',closed_build_audit_passed=True,Console_CLI_checked=True,runtime=file_record(O/'Console-runtime.json'),runtime_fingerprint=runtime['runtime_fingerprint'],source_commit=q['source_commit'],Pulse_commit=q['Pulse_commit'],scientific_worker_admitted=False,native_preflights_completed=0,scientific_models_executed=False,old_runtime_replaced=False,source_unchanged=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_build_outcome_unchanged=True,no_build_or_model_retry=True));raise
