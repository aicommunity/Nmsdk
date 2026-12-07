from pathlib import Path
import json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=sys.stderr=log
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(*a):
 r=subprocess.run(['git','-C',str(c),*a],capture_output=True,timeout=120);assert r.returncode==0,r.stderr.decode();return r.stdout
registry=lease=None;stop=threading.Event();errors=[];monitor_thread=None
def reserve(label):
 global lease
 assert lease is None and shutil.disk_usage(out).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
 lease=registry.reserve(q['job_id']+'-'+label,[dict(path=str(p),access=a)for p,a in[(Path(q['actor']),'read'),(Path(q['baseline_controls']),'read'),(Path(q['baseline_audit']).parent,'read'),(c,'write'),(out,'write'),(Path(q['inputs']),'write')]],ttl_seconds=7800,demands=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=q['maximum_new_bytes']))
 write(out/(label+'-reservation.json'),lease)
def release(label):
 global lease
 assert lease is not None;registry.release(lease['token'],note=label+' Python closed; native owns its separate reservation');lease=None
def monitor():
 while not stop.wait(5):
  try:
   assert shutil.disk_usage(out).free>=q['minimum_free_bytes'],'Data_free_floor'
   assert sum(_allocated_output_bytes(Path(p))for p in [str(c),str(out),q['inputs'],q['native_output']]if Path(p).exists())<=q['maximum_new_bytes'],'threshold_output_ceiling'
   if lease is not None:registry.heartbeat(lease['token'],ttl_seconds=7800)
  except BaseException as e:
   errors.append(str(e));write(out/'resource-limit.json',dict(error=str(e),only_owned_unit_stopped=True))
   actual=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
   assert actual.endswith('/'+q['unit']+'.service')
   subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',q['unit']+'.service'],check=True);return
def python(label,args,wall):
 assert not errors
 write(out/(label+'-started.json'),dict(command=[sys.executable,'-B',*args],maximum_wall_seconds=wall))
 with(out/(label+'-stdout.log')).open('xb')as stdout,(out/(label+'-stderr.log')).open('xb')as stderr:
  r=subprocess.run([sys.executable,'-B',*args],cwd=q['actor'],stdout=stdout,stderr=stderr,timeout=wall)
 write(out/(label+'-closed.json'),dict(returncode=r.returncode,child_closed=True))
 assert not errors and r.returncode==0,label+'_failed'
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before)
 prior=Path(q['baseline_controls']);spec=load(prior/'specification.json');baseline=Path(spec['output'])
 assert inspect(baseline/'process/contained')['all_processes_closed']
 audit_path=Path(q['baseline_audit']);audit=load(audit_path);audit_record=file_record(audit_path)
 assert audit['complete_source_history_audited']and audit['source_model_revision']==q['model_revision']and audit['native_evidence']['metrics']['pooled_counts']['TP']==0
 runtime=load(prior/'runtime.json');assert source_closure(Path(spec['sdk_source']))==runtime['source_closure']and runtime['runtime_fingerprint']==q['runtime_fingerprint']
 registry=Reservations.open_existing(Path(q['registry']));capacity=registry.inspect();assert capacity['reserved']['slots']==0
 assert capacity['capacity']['disk_bytes']>=q['maximum_new_bytes']and capacity['capacity']['memory_bytes']>=17*1024**3
 monitor_thread=threading.Thread(target=monitor,daemon=True);monitor_thread.start()
 prepared=c/'prepared';prepared.mkdir()
 reserve('prepare');python('prepare',['-m','Scripts.StructTrain.TimeLearner.prepared_threshold','--controls',str(prior),'--destination',str(prepared),'--inputs',q['inputs'],'--output',q['native_output'],'--run-id',q['run_id']],7200);release('prepare')
 proposal=load(prepared/'proposal.json');assert proposal['complete_source_history_preserved']and proposal['actual_threshold_confirmation_required']and proposal['training_completed']is False
 write(out/'proposal-summary.json',{k:v for k,v in proposal.items()if k!='rows'})
 git('add','prepared');git('commit','-m','Freeze one Same-Matrix Classic cap24 candidate before real native confirmation; original stopped Train preserved')
 write(out/'prepared-controls.json',dict(commit=git('rev-parse','HEAD').decode().strip(),proposal=file_record(prepared/'proposal.json'),specification=file_record(prepared/'specification.json')))
 python('native',[str(prepared/'worker.py'),'--controls',str(prepared)],q['native_wall_seconds']+300)
 assert inspect(Path(q['native_output'])/'process/contained')['all_processes_closed']
 reserve('audit');python('audit',['-m','Scripts.StructTrain.TimeLearner.audit_prepared_diagnostic','--controls',str(prepared),'--output',str(out/'independent-audit.json')],7200);release('audit')
 result=load(out/'independent-audit.json');assert result['complete_source_history_audited']and result['protocol']=='historical_same_matrix'and result['training_completed']is False
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before and file_record(audit_path)==audit_record and source_closure(Path(spec['sdk_source']))==runtime['source_closure']
 write(out/'source-after.json',before)
 write(out/'terminal.json',dict(execution='completed',validity='valid',actual_threshold=proposal['threshold'],baseline_counts=audit['native_evidence']['metrics']['pooled_counts'],actual_candidate_counts=result['native_evidence']['metrics']['pooled_counts'],observations=8,frozen_model_verified=result['native_evidence']['frozen_model_verified'],complete_source_history_audited=True,actual_spikes_not_offline_predictions=True,source_model_revision=result['source_model_revision'],training_completed=False,independent_evaluation=False,protocol='historical_same_matrix',temporal_figures_pending=True,full_primary_archival_pending=True,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 stop.set()
 if monitor_thread is not None:monitor_thread.join(timeout=10)
 if lease is not None:release('failed-Python-phase')
