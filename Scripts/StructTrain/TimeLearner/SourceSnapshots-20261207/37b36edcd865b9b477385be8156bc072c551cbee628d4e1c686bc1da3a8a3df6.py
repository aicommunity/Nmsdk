from tl_remote_api_20261130 import *
import concurrent.futures
jobs={
 'elder-readback-size':('11',r'''from pathlib import Path
import subprocess,json
B=Path('/home/user/timelearner-refactor/readbacks');p=subprocess.run(['du','-x','-B1','--max-depth=1',str(B)],capture_output=True,text=True,timeout=45);rows=[]
for l in p.stdout.splitlines():n,f=l.split('\t',1);rows.append((int(n),f))
print(json.dumps(dict(rc=p.returncode,top=sorted(rows,reverse=True)[:32],error=p.stderr[-500:])))
'''),
 'branchpsi25-test-audit':('8',r'''from pathlib import Path
import json,sys,datetime
B=Path('D:/Projects/TimeLearnerWorker');A=B/'source-large-observation-calibration-20261130';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.runtime import file_record
j='branchns-psi25-m40-win8-diagnostic-recognition-20261130';r={}
for phase in ['confirmation','frozen-test']:
 N=B/'jobs'/(j+'-'+phase)/'native';job=json.loads((N/'job.json').read_bytes());files=[N/'job.json',N/'execution.json',N/'evaluation.json',*sorted(N.glob('trial-*.json'))];before=[file_record(p)for p in files];audit=audit_execution('physical-model-evaluate',N,job,(job['source_model_data'],));spec,obs=load_physical_model_data_evaluation(N/'evaluation.json');timing=summarize_trial_timing(spec,obs,audit['metrics']);assert before==[file_record(p)for p in files];r[phase]=dict(audit=audit,timing=timing,files_unchanged=True,files=before)
print(json.dumps(dict(new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),phases=r)))
''','C:/Python313/python.exe')}
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed({ex.submit(remote,k,*v,timeout=55):k for k,v in jobs.items()}):
  try:r=f.result();print(json.dumps(r)[:4000])
  except Exception as e:print(str(e))
p=T/'tl-cycle-classic11-dispatch-20261130.py';s=p.read_text('utf8');s=s.replace("script=s[a:b].replace(","script=s[a:b].replace(\"j+'-controller')/'contained'\",\"j+'-controller')/'process/contained'\").replace(");(T/'tl-cycle-classic11-dispatch-r3-20261130.py').write_text(s,'utf8')
