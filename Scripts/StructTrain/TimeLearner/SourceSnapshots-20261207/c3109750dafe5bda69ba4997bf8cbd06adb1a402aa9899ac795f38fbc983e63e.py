from pathlib import Path
import os,sys,json,time,hashlib,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];start=time.monotonic()
def need(v,why):
 if not v:raise RuntimeError(why)
try:
 need(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']and hashlib.sha256((C/'campaign.json').read_bytes()).hexdigest()==q['campaign_sha256'],'campaign_launcher_input_changed')
 for dependency in q['after_jobs']:
  D=B/'readbacks'/dependency
  while not(D/'terminal.json').is_file():
   need(not(D/'failure.json').exists()and time.monotonic()-start<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'campaign_predecessor_failed_or_wait_ended:'+dependency);time.sleep(5)
  t=json.loads((D/'terminal.json').read_bytes());need(t['execution']=='completed','campaign_predecessor_not_completed')
  if dependency==q['preparation_job']:need(t['testsRun']==3 and t['skipped']==0 and t['actor_commit']==q['actor_commit'],'campaign_actual_source_gate_not_passed')
 sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.frozen_cadence_campaign import run
 run(C/'campaign.json')
except BaseException as e:
 O.mkdir(exist_ok=True)
 p=O/'launch-failure.json'
 if not p.exists():
  with p.open('x',encoding='utf8')as f:json.dump(dict(reason=repr(e),traceback=traceback.format_exc(),source_files_retained=True,no_automatic_retry=True),f,indent=2)
 raise
