from pathlib import Path
import datetime,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent
q=json.loads((c/'request.json').read_bytes())
out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
sys.path.insert(0,q['source'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def inventory(p):return {f.relative_to(p).as_posix():file_record(f) for f in p.rglob('*')if f.is_file()}
lease=registry=None;child=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 source=Path(q['source']);before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before)
 old=Path(q['preceding_output']);owner=load(old/'owner.json')
 try:
  parts=Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split()
  assert parts[19]!=owner['start_ticks'] or parts[0]in('Z','X'),'preceding renderer still alive'
 except FileNotFoundError:pass
 for name in ['baseline','candidate']:
  result=load(old/(name+'-process-result.json'));assert result['all_processes_closed']
  assert inspect(old/(name+'-process/contained'))['all_processes_closed']
 assert load(old/'candidate-process-result.json')['reason']=='Elder_recorded_plot_disk_budget'
 assert load(old/'baseline-process-result.json')['execution']=='completed'
 baseline=old/'baseline';baseline_report=load(baseline/'report.json')
 assert baseline_report['trial_count']==8 and baseline_report['all_patterns_and_somas_rendered']
 baseline_before=inventory(baseline);inputs=old/'inputs';input_before=inventory(inputs)
 write(out/'baseline-before.json',baseline_before);write(out/'inputs-before.json',input_before)
 nas=Path(q['archive_root']);assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 cache=Path(q['derived_cache']);assert cache.parent.resolve()==(nas/'cache/timelearner').resolve() and not cache.exists()
 assert shutil.disk_usage(nas).free>q['minimum_NAS_free_bytes']+q['maximum_NAS_cache_bytes']
 assert shutil.disk_usage(out).free>q['minimum_root_free_bytes']+q['maximum_root_output_bytes']
 cache.mkdir();write(out/'two-filesystem-budget.json',dict(local_root=dict(maximum_bytes=q['maximum_root_output_bytes'],minimum_free_bytes=q['minimum_root_free_bytes'],role='process metadata and logs only'),NAS=dict(path=str(cache),maximum_bytes=q['maximum_NAS_cache_bytes'],minimum_free_bytes=q['minimum_NAS_free_bytes'],role='bounded derived recorded-waveform cache and compressed publication'),local_scalar_ledger_does_not_cover_NAS=True,models_recalculated=False))
 registry=Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
 lease=registry.reserve('Classic-Rs-gallery-recovery-fr1110',[dict(path=str(p),access=a)for p,a in[(source,'read'),(c,'read'),(old,'read'),(out,'write')]],ttl_seconds=21600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=q['maximum_root_output_bytes']))
 write(out/'reservation.json',lease)
 os.environ['MPLCONFIGDIR']=str(cache/'matplotlib');os.environ['XDG_CACHE_HOME']=str(cache/'xdg');os.environ['PYTHONDONTWRITEBYTECODE']='1'
 runtime=load(old/'runtime.json');last=[0.]
 def monitor(_=None):
  if time.monotonic()-last[0]<2:return
  last[0]=time.monotonic();registry.heartbeat(lease['token'],ttl_seconds=21600)
  record=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),root_free=shutil.disk_usage(out).free,root_allocated=_allocated_output_bytes(out),NAS_free=shutil.disk_usage(cache).free,NAS_allocated=_allocated_output_bytes(cache))
  with(out/'monitor.jsonl').open('a')as f:f.write(json.dumps(record)+'\n')
  assert record['root_free']>q['minimum_root_free_bytes'] and record['root_allocated']<q['maximum_root_output_bytes'],'root_metadata_budget'
  assert record['NAS_free']>q['minimum_NAS_free_bytes'] and record['NAS_allocated']<q['maximum_NAS_cache_bytes'],'NAS_derived_cache_budget'
 candidate=cache/'candidate'
 child=out/'candidate-process/contained'
 result=execute(runtime,['-B','-m','Scripts.StructTrain.TimeLearner.prepared_diagnostic_report','--audit',str(inputs/'candidate/independent-audit.json'),'--output',str(candidate),'--python-source',str(source),'--native-directory',str(inputs/'candidate/native')],source,out/'candidate-process',7200,memory_bytes=3*1024**3,tasks=128,monitor=monitor)
 write(out/'candidate-process-result.json',result)
 assert result['execution']=='completed' and result['all_processes_closed'],'recorded candidate rendering failed'
 report=load(candidate/'report.json')
 assert report['trial_count']==8 and report['all_patterns_and_somas_rendered'] and report['native_input_overlay'] and report['full_observation_windows'] and report['downsampling']is False and report['source_classifications_unchanged']
 assert {k:report['counts'][k]for k in ['TP','FP','FN','TN']}==dict(TP=1,FP=0,FN=0,TN=7)
 assert inventory(baseline)==baseline_before and inventory(inputs)==input_before and _source_snapshot(source,q['source_commit'])==before,'frozen source changed'
 write(out/'source-after.json',before)
 reports={name:dict(report=file_record(folder/'report.json'),counts=load(folder/'report.json')['counts'],threshold=load(folder/'report.json')['threshold'])for name,folder in [('baseline',baseline),('candidate',candidate)]}
 write(out/'render-completed.json',dict(reports=reports,observations=16,reused_complete_baseline=True,original_partial_candidate_preserved=True,manual_visual_acceptance=False,new_Train=False,scientific_verdict=None))
 files={}
 for prefix,folder in [('baseline',baseline),('candidate',candidate),('inputs',inputs),('orchestration',out)]:
  for p in folder.rglob('*'):
   if p.is_file() and p.name not in ['worker.log','monitor.jsonl']:files[prefix+'/'+p.relative_to(folder).as_posix()]=p
 packed=create_native_bundle(files,cache/'gallery-packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 monitor();assert inventory(baseline)==baseline_before and inventory(inputs)==input_before
 catalog=dict(kind='Classic_Rs_complete_recorded_response_gallery',schema_version=1,source_commit=q['source_commit'],reports=reports,objects={n:store(cache/'gallery-packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],observations=16,all_soma_and_LT_and_actual_inputs=True,full_observation_windows=True,downsampling=False,manual_visual_acceptance=False,models_recalculated=False,source_protocol='historical_same_matrix',training_completed=False,original_partial_attempt_preserved=str(old),scientific_verdict=None)
 write(out/'catalog.json',catalog);p=nas/q['catalog'];assert not p.exists();write(p,catalog)
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=store(p,nas),catalog_path=str(p),observations=16,members=len(packed['members']),manual_visual_acceptance=False,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and (child is None or not(child/'request.json').exists()or inspect(child)['all_processes_closed']):registry.release(lease['token'],note='Recorded-data cache renderer closed; original experiment and partial figures preserved')
