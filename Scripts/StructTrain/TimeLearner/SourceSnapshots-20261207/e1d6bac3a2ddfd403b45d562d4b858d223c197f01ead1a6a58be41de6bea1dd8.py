from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,importlib.util,json,os,subprocess,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'queue.json').read_bytes());source=Path(d['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
s=importlib.util.spec_from_file_location('original_closed_kernel_checks',profile/'audit-closed-build.py');checks=importlib.util.module_from_spec(s);s.loader.exec_module(checks)
def write(name,value):
 p=c/name;t=p.with_name(p.name+'.new');t.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode());os.replace(t,p)
def state(name):write('queue-state.json',dict(stage=name,observed_utc=datetime.now(timezone.utc).isoformat(),scientific_verdict=None))
def tasks():
 script="$s=New-Object -ComObject Schedule.Service;$s.Connect();@($s.GetFolder([string][char]92).GetTasks(0)|Where-Object {$_.Name -like 'TimeLearner-*'}|ForEach-Object {@{name=$_.Name;instances=$_.GetInstances(0).Count}})|ConvertTo-Json -Compress"
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=30,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
 v=json.loads(p.stdout.decode('utf-8-sig'));return v if isinstance(v,list) else [v]
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p
 write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert file_record(c/'supervisor.py')==d['supervisor'] and file_record(Path(d['build_specification']))==d['build_specification_record']
 previous=Path(d['previous_output']);start=time.monotonic();state('waiting-for-original-native114-kernel-and-task-closure')
 while True:
  if (c/'cancel.request').exists():raise RuntimeError('queue_cancelled_prior_native_tests_not_stopped')
  if time.monotonic()-start>d['maximum_wait_seconds']:raise TimeoutError('original_native114_closure_wait_budget')
  active=[t for t in tasks() if t['instances'] and t['name']!=d['task_name']]
  process=previous/'native-gate/process/result.json';terminal=previous/'terminal.json'
  if not active and process.exists() and terminal.exists():
   r=json.loads(process.read_bytes());assert r['validity']=='valid' and r['all_processes_closed'] is True and r['cooperative_capture']=='completed'
   assert r['execution']=='process_error' and r['returncode']==1
   kernel=checks.verify_original_kernel(json.loads((previous/'native-gate/process/owned-process.json').read_bytes()))
   original_cohort=json.loads(Path(d['previous_cohort']).read_bytes())['expected_test_ids']
   new_cohort=json.loads(Path(d['cohort']).read_bytes())['expected_test_ids'];assert set(original_cohort)==set(new_cohort) and len(new_cohort)==114
   inventory=audit_junit(previous/'native-gate/native.xml',original_cohort)
   assert set(inventory['failed_test_ids'])==set(d['expected_original_fixture_failures']),'additional_original_native_regressions_require_review'
   write('previous-native-closure.json',dict(process=file_record(process),terminal=file_record(terminal),raw_original_result=r,kernel=kernel,JUnit_inventory=inventory,source_tests_not_restarted=True));break
  time.sleep(20)
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>6*1024**3
 worker=profile/'sdk-build.py';assert file_record(worker)==d['build_worker']
 state('running-fresh-corrected-sdk-build')
 with (c/'build-stdout.log').open('xb') as out,(c/'build-stderr.log').open('xb') as err:
  p=subprocess.run([sys.executable,'-B','-X','utf8',str(worker),'--specification',d['build_specification']],cwd=source,
   stdout=out,stderr=err,timeout=9000,creationflags=subprocess.CREATE_NO_WINDOW,
   env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0'))
 output=Path(d['build_output']);terminal=json.loads((output/'terminal.json').read_bytes());raw=json.loads((output/'build-result.json').read_bytes())
 assert raw['all_processes_closed'] is True
 write('queue-terminal.json',dict(stage='build-worker-returned-awaiting-artifact-and-native-review',build_worker_returncode=p.returncode,
  original_build_terminal=terminal,original_build_result=raw,build_outcome_unchanged=True,native_tests_started=False,
  scientific_Train_started=False,scientific_worker_admitted=False,scientific_verdict=None))
 state('awaiting-artifact-audit-and-corrected-native-tests')
except BaseException as error:
 write('queue-exception.json',dict(reason=str(error),traceback=traceback.format_exc(),prior_native_not_restarted=True,scientific_Train_started=False,scientific_verdict=None));raise
