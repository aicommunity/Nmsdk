import sys,os,json,threading,shutil,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
base=Path('/home/user/Nmsdk-experiments');source=Path(q['python_source']);inputs=Path(q['input_root']);archive=Path(q['archive_root']);out=base/'readbacks'/q['job_id'];assert not out.exists()
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner import external_archive,tree_primary_bundle
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest,_artifact_files
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_inventory
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
assert json.loads((inputs/'terminal.json').read_bytes())['execution']=='completed'
assert os.sched_getaffinity(0)==set(q['scheduling']['cpu_affinity']) and os.getpriority(os.PRIO_PROCESS,0)==q['scheduling']['nice']
registry=Reservations.open_existing(base/'resource-reservations.sqlite3');volume=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((source,'read'),(control,'read'),(inputs,'read'),(out,'write'))],ttl_seconds=2400,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_new_bytes']))
end=threading.Event();errors=[];vlease=None;accepted=False

def write(name,value):
 with (out/name).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def guard():
 assert not errors,errors
 assert _allocated_output_bytes(out)<q['maximum_new_bytes'],'recorded_restore_output_budget'
 for p in (base,archive):assert shutil.disk_usage(p).free>=q['minimum_free_bytes'],'recorded_restore_disk_floor'
def watch():
 while not end.wait(5):
  try:
   registry.heartbeat(lease['token'],ttl_seconds=2400)
   if vlease is not None:volume.heartbeat(vlease['token'],ttl_seconds=2400)
   guard()
  except BaseException as error:
   errors.append(str(error));return
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=watch,daemon=True);thread.start()
 before=source_closure(source);assert before['root']['head']==q['source_commit'];guard()
 captured=json.loads((inputs/'result.json').read_bytes());assert captured['Data4_publication_completed'] is False
 assert captured['original_bytes_preserved'] is True and len(captured['conversions'])==14
 guard();paths={'primary.tar.xz':inputs/'captured/bundle/primary.tar.xz','bundle.json':inputs/'captured/bundle/bundle.json','result.json':inputs/'captured/result.json'}
 assert sum(p.stat().st_size for p in paths.values())<=q['maximum_archive_bytes'],'recorded_archive_budget'
 vlease=volume.reserve(q['job_id']+'-Data4',[dict(path=str(archive/'objects/sha256'),access='write')],ttl_seconds=2400,demands=dict(disk_bytes=q['maximum_archive_bytes']));write('archive-reservation.json',vlease)
 refs={name:external_archive.store(p,archive) for name,p in paths.items()};write('Data4-references.json',refs)
 volume.release(vlease['token'],note='Closed RunManifest6 bundle objects published and SHA readback checked');vlease=None
 cache=out/'archive-cache';(cache/'bundle').mkdir(parents=True)
 for name,ref in refs.items():
  target=cache/name if name=='result.json' else cache/'bundle'/name
  external_archive.materialize(ref,target,archive)
  first=file_record(target);assert file_record(target)==first and first['sha256']==ref['sha256'] and first['size']==ref['bytes']
 restored=tree_primary_bundle.restore(cache/'result.json',out/'restored',restore_links=True);write('restore.json',restored)
 expected=q['original_inventory'];actual={}
 for p in (out/'restored/original').rglob('*'):
  if p.is_file():
   r=file_record(p);actual[p.relative_to(out/'restored/original').as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
 assert actual==expected,'published_original_bytes_changed'
 from Scripts.StructTrain.TimeLearner.recording_observations import load_recorded_observation
 from Scripts.StructTrain.TimeLearner.recording_recognition_convert import _bits
 from Scripts.StructTrain.TimeLearner.native_evidence import load,audit_probe,EvidenceError
 from Scripts.StructTrain.TimeLearner.recognition_trial_evidence import audit_recognition_trial
 from Scripts.StructTrain.TimeLearner.calibrated_evidence import audit_calibrated_state
 from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
 from Scripts.StructTrain.TimeLearner.trace_io import probe_rows
 import struct,itertools
 models={};audits=[];model_audits={}
 for model in ('Classic','Branch'):
  prefix=model+'_2000_N1_learned_boundary_configured_recognition_11_production_calibration_seed'
  models[model]=load(out/'restored/original'/(prefix+'_calibrated_state.json'))
  model_audits[model]=audit_calibrated_state(models[model],load_case(out/'restored/original'/(prefix+'_learned_state.json')))
 def scientific(o,p):
  try:return dict(result=audit_recognition_trial(o,p))
  except EvidenceError as e:return dict(refused=str(e))
 for row in captured['conversions']:
  original=out/'restored/original'/row['source_name'];target=out/'restored/converted'/row['target']
  if row['type']=='recognition':
   legacy=load(original);decoded=load_recorded_observation(target/'trial.json');assert _bits(decoded)==_bits(legacy)
   left=scientific(legacy,models[row['model']]);right=scientific(decoded,models[row['model']]);assert left==right
   if row['trial'] in ('0','1','2','3'):assert 'result' in left
   audits.append(dict(model=row['model'],trial=row['trial'],type='recognition',same_scientific_audit=True,audit=left,complete=decoded['complete'],valid=decoded['valid'],reason=decoded['reason']))
  else:
   packet=load(out/'restored/original'/row['packet_name']);left=audit_probe(packet,original);right=audit_probe(packet,target/'recording.nmrec');assert left==right
   a=iter(probe_rows(original,packet));b=iter(probe_rows(target/'recording.nmrec',packet));assert next(a)==next(b);count=0
   for l,r in itertools.zip_longest(a,b):
    assert l is not None and r is not None
    assert struct.pack('<'+'d'*len(l),*[float(x) for x in l])==struct.pack('<'+'d'*len(r),*[float(x) for x in r]);count+=1
   audits.append(dict(model=row['model'],type='probe',samples=count,same_scientific_audit=True,audit=left))
  guard()
 assert audits==captured['audits'] and model_audits==captured['model_audits']
 assert source_closure(source)==before and file_record(Path(__file__))['sha256']==q['driver_sha256'];guard()
 write('result.json',dict(execution='completed',archive_references=refs,restore=restored,original_files=len(actual),original_bytes=sum(r['bytes'] for r in actual.values()),original_bytes_preserved=True,conversions=14,audits=audits,model_audits=model_audits,Data4_publication_completed=True,plots_pending=True,native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as error:
 if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
 raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 if vlease is not None:volume.release(vlease['token'],note='Owned Data4 operation closed; failed attempt retained')
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None))
 registry.release(lease['token'],note='Owned synchronous recorded restore and plotting finished')
