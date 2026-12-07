from pathlib import Path
import sys,os,json,datetime,traceback,subprocess,ctypes
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');c=b/'controls/branch-a71-repeat-primary-fp16';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 api=ctypes.WinDLL('kernel32',use_last_error=True);api.GetCurrentProcess.restype=ctypes.c_void_p;api.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;times=[ctypes.c_ulonglong()for _ in range(4)];assert api.GetProcessTimes(api.GetCurrentProcess(),*[ctypes.byref(x)for x in times]);write(c/'owner.json',dict(pid=os.getpid(),creation_filetime=str(times[0].value)))
 sys.path.insert(0,str(b/'source-data-conversion-diagnostic-fn34'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 kmod,k=_kernel();prior=b/'controls/branch-a71-repeat-launch-fn66';assert not live(kmod,k,json.loads((prior/'owner.json').read_bytes()));result=json.loads((prior/'result.json').read_bytes());assert result['all_eight_waveforms_and_events_preserved']and result['compared_trials']==8
 name='branch-a71-native-transfer-repeat-win8-fn66';native=b/'jobs'/name;assert not live(kmod,k,json.loads((native/'process/owned-process.json').read_bytes()));assert json.loads((native/'process-result.json').read_bytes())['all_processes_closed'];sources={}
 for label,root in [('coordinator',prior),('repeat/controls',b/'controls'/name),('repeat/inputs',b/'jobs'/(name+'-inputs')),('repeat/output',native)]:
  for f in root.rglob('*'):
   assert not f.is_symlink()and not f.is_junction()
   if f.is_file():sources[label+'/'+f.relative_to(root).as_posix()]=f
 packed=create_native_bundle(sources,c/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(c/'producer-result.json',dict(kind='timelearner_Windows8_complete_native_repeat_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(c/'packed'/n)for n in ['bundle.json','primary.tar.xz']},baseline_catalog='experiments/2026-11-26/Windows8-native-transfer-fn72.json',counts=result['counts'],all_eight_responses_preserved=True,all_native_groups_closed=True,independent_restoration_pending=True,new_training=False,scientific_verdict=None))
 actor=b/'source-native-closing-admission-fp12';assert not actor.exists();git='C:/Program Files/Git/cmd/git.exe';commands=[]
 def run(args):
  r=subprocess.run([git,'-c','gc.auto=0','-c','maintenance.auto=false',*args],capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW);commands.append(dict(arguments=args,returncode=r.returncode,stdout=r.stdout.decode(errors='replace')[-2000:],stderr=r.stderr.decode(errors='replace')[-2000:]));assert r.returncode==0,commands[-1]
 run(['clone','--filter=blob:none','--depth','1','--single-branch','--branch','codex/timelearner-parameterized-native-gates-20261126','--no-checkout','https://github.com/aicommunity/Nmsdk.git',str(actor)]);run(['-C',str(actor),'config','core.autocrlf','false']);run(['-C',str(actor),'sparse-checkout','init','--cone']);run(['-C',str(actor),'sparse-checkout','set','Scripts']);run(['-C',str(actor),'checkout','--detach','bae263b991feb5c82b6c85b2aea5565847efff9f']);write(c/'next-actor-preparation.json',dict(actor=str(actor),root_commit='bae263b991feb5c82b6c85b2aea5565847efff9f',commands=commands,actor_prepared_not_used_to_bypass_pending_gate=True));write(c/'terminal.json',dict(execution='completed',repeat_primary_packed=True,next_actor_prepared=True,study_not_started=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
