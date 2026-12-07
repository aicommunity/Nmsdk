from pathlib import Path
import datetime,json,sys,os,traceback,time
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'supervisor-owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 prior=b/'controls/classic-policy4-recognition-baseline-dj10';out=b/'jobs/classic-policy4-data2-baseline8-dj10';start=time.monotonic();write(c/'waiting.json',dict(source=str(out),maximum_wait_seconds=3600,native_job_started=False))
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import live
 while True:
  assert not(prior/'exception.json').exists()and not(out/'exception.json').exists(),'baseline_failed'
  terminal=(prior/'terminal.json').is_file()and(out/'terminal.json').is_file()
  p=prior/'owner.json';closed=p.is_file()and not live(api,k,json.loads(p.read_bytes()))
  owners=list(out.rglob('owned-process.json'));closed=closed and owners and all(not live(api,k,json.loads(p.read_bytes()))for p in owners)
  if terminal and closed:break
  assert time.monotonic()-start<3600,'baseline_not_closed_within_declared_observation_wait'
  time.sleep(5)
 runtime=json.loads((b/'controls/classic-policy4-primary-audit-dj4/analysis-runtime.json').read_bytes());runtime['build_flags']=dict(runtime['build_flags'],role='physical_DATA_baseline_threshold_proposal');runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'runtime.json',runtime)
 with _environment({key:runtime['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=900,lock_file=c/'metadata.lock',cooperative_capture=False)
 write(c/'process-result.json',result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed'],'summary_metadata_process_incomplete'
except BaseException as e:
 write(c/'supervisor-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
