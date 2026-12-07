from pathlib import Path
import os,sys,json,time,hashlib,subprocess,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];start=time.monotonic()
def need(v,why):
 if not v:raise RuntimeError(why)
try:
 need(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']and hashlib.sha256((C/'campaign-template.json').read_bytes()).hexdigest()==q['campaign_template_sha256'],'Ns_campaign_launcher_input_changed');P=B/'readbacks'/q['preparation_job']
 while not(P/'terminal.json').is_file():
  need(not(P/'failure.json').exists()and time.monotonic()-start<18000 and not(C/'cancel.request').exists(),'Ns_campaign_predecessor_failed_or_wait_ended');time.sleep(5)
 t=json.loads((P/'terminal.json').read_bytes());need(t['execution']=='completed'and t['testsRun']==3 and t['skipped']==0 and t['actor_commit']==q['actor_commit'],'Ns_campaign_actual_source_gate_not_passed');source=t['source_catalogue'];p=Path(source['path']);raw=p.read_bytes();need(len(raw)==source['size']and hashlib.sha256(raw).hexdigest()==source['sha256']and p.parent==P,'Ns_campaign_preflight_source_changed');campaign=json.loads((C/'campaign-template.json').read_bytes());need(campaign['source_catalogue']is None,'Ns_campaign_template_not_unresolved');campaign['source_catalogue']=source
 def git(*args):return subprocess.check_output(['git','-C',str(C),*args],stderr=subprocess.STDOUT)
 need(not git('status','--porcelain','--untracked-files=all').strip(),'Ns_campaign_controls_not_clean');p=C/'campaign.json'
 with p.open('x',encoding='utf8')as f:json.dump(campaign,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 git('add','--','campaign.json');git('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Bind verified Ns source before declaring cadence conditions');need(not git('status','--porcelain','--untracked-files=all').strip(),'Ns_campaign_source_not_committed')
 sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.frozen_cadence_campaign import run
 run(p)
except BaseException as e:
 O.mkdir(exist_ok=True);p=O/'launch-failure.json'
 if not p.exists():
  with p.open('x',encoding='utf8')as f:json.dump(dict(reason=repr(e),traceback=traceback.format_exc(),source_files_retained=True,no_automatic_retry=True),f,indent=2)
 raise
