from pathlib import Path
import sys,os,json,datetime,traceback,ctypes
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');c=b/'controls/branch-fourth-reference-preparation-fp19';actor=b/'source-native-closing-admission-fp12';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 api=ctypes.WinDLL('kernel32',use_last_error=True);api.GetCurrentProcess.restype=ctypes.c_void_p;api.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;times=[ctypes.c_ulonglong()for _ in range(4)];assert api.GetProcessTimes(api.GetCurrentProcess(),*[ctypes.byref(x)for x in times]);write(c/'owner.json',dict(pid=os.getpid(),creation_filetime=str(times[0].value)))
 sys.path.insert(0,str(actor));from Scripts.StructTrain.TimeLearner import prepared_physical_study as study
 import subprocess
 for suffix,policy in [('reset','reset_per_trial'),('preserve','preserve_neuron_dynamics')]:
  run='branch-fourth-t960-'+suffix+'-win8-fp19';destination=b/'controls'/run;destination.mkdir(exist_ok=False);(destination/'.gitattributes').write_bytes(b'* -text\n');declaration=dict(kind='timelearner_physical_study_preparation',schema_version=3,worker_root=str(b),source_controls=str(b/'controls/branch-a71-native-transfer-repeat-win8-fn66'),destination=str(destination),inputs=str(b/'jobs'/(run+'-inputs')),output=str(b/'jobs'/run),run_id=run,study=dict(protocol='fourth_pulse_history',fourth_from_first_ticks=960,reset_policy=policy),python_source=str(actor),python_root='bae263b991feb5c82b6c85b2aea5565847efff9f',execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=7200));write(destination/'declaration.json',declaration);prepared=study.prepare(declaration);write(c/(suffix+'-prepared.json'),dict(controls=str(destination),result=prepared,native_not_started=True));git='C:/Program Files/Git/cmd/git.exe';subprocess.run([git,'init','-b','codex/'+run,str(destination)],check=True,creationflags=subprocess.CREATE_NO_WINDOW,stdout=log,stderr=log)
  for args in [['add','.'],['-c','user.name=TimeLearner Worker','-c','user.email=timelearner@localhost','commit','-m','Prepare original-fourth reference after verified native repeat']]:subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(destination),*args],check=True,creationflags=subprocess.CREATE_NO_WINDOW,stdout=log,stderr=log)
 write(c/'terminal.json',dict(execution='completed',reference_controls_prepared=2,native_experiment_started=False,waiting_for_server_gate19=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
