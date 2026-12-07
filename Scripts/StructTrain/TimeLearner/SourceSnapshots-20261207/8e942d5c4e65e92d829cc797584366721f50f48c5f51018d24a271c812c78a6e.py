from pathlib import Path
import json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
lease=registry=None;monitor_stop=threading.Event();monitor_errors=[];thread=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 actor=Path(q['actor']);source=Path(q['primary']);before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before)
 assert file_record(source/'run-manifest.json')==q['source_manifest']
 terminal=load(source.parent/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['model_revision']==q['model_revision']and terminal['training_outcome']=='budget_exhausted'
 registry=Reservations.open_existing(Path('/home/user/Nmsdk-experiments/resource-reservations.sqlite3'));r=registry.inspect();assert r['reserved']['slots']==0 and r['capacity']['disk_bytes']>=q['maximum_new_bytes']
 assert shutil.disk_usage(out).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
 lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(actor,'read'),(source,'read'),(c,'read'),(out,'write')]],ttl_seconds=14400,demands=dict(slots=1,memory_bytes=14*1024**3,disk_bytes=q['maximum_new_bytes']));write(out/'reservation.json',lease)
 def monitor():
  while not monitor_stop.wait(10):
   try:
    registry.heartbeat(lease['token'],ttl_seconds=14400)
    assert shutil.disk_usage(out).free>=q['minimum_free_bytes'],'portable_search_disk_floor'
    assert _allocated_output_bytes(out)<=q['maximum_new_bytes'],'portable_search_output_ceiling'
   except BaseException as e:
    monitor_errors.append(str(e));write(out/'resource-limit.json',dict(reason=str(e)))
    actual=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2];assert actual.endswith('/'+q['unit']+'.service')
    subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',q['unit']+'.service'],check=True);return
 thread=threading.Thread(target=monitor,daemon=True);thread.start()
 files={}
 for p in source.rglob('*'):
  assert not p.is_symlink()
  if p.is_file():files['training/'+p.relative_to(source).as_posix()]=p
 assert files and sum(p.stat().st_size for p in files.values())<=q['maximum_expanded_bytes']
 write(out/'source-inventory.json',{n:file_record(p)for n,p in files.items()})
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 inclusion=verify_pipeline_archive(out/'packed/primary.tar.xz',packed,maximum_bytes=q['maximum_expanded_bytes'],compatibility=ALIAS_ADAPTER);write(out/'packaged-inclusion.json',inclusion)
 restored=out/'canonical';proof=restore_native_bundle(out/'packed/bundle.json',restored,compatibility=ALIAS_ADAPTER);write(out/'restoration.json',proof)
 assert file_record(source/'run-manifest.json')==q['source_manifest']and not monitor_errors
 args=[sys.executable,'-B','-m','Scripts.StructTrain.TimeLearner','analyze',str(restored/'training/run-manifest.json'),'--format','native-search-history','--maximum-summary-bytes',str(512*1024**2),'--output',str(out/'search-report.json')]
 write(out/'analysis-command.json',dict(arguments=args,full_production_audit_required=True))
 with(out/'analysis-stdout.log').open('xb')as stdout,(out/'analysis-stderr.log').open('xb')as stderr:r=subprocess.run(args,cwd=actor,stdout=stdout,stderr=stderr,timeout=7200)
 write(out/'analysis-process-closed.json',dict(returncode=r.returncode));assert r.returncode==0 and not monitor_errors
 document=load(out/'search-report.json');assert document['validity']=='valid'and document['evaluation_verdict']is None
 a=document['analysis'];assert a['data_audit']['run_evidence_consistent']and a['actual_model_revision']==q['model_revision']and a['outcome']=='budget_exhausted';h=a.get('historical_search',a);points=h['recorded_candidate_measurements'];rows={}
 for index in range(h['input_count']):
  selected=[v for v in points if v['input_index']==index];ready=[v for v in selected if v['within_timing']]
  rows[str(index)]=dict(measured_candidates=len(selected),timing_ready_candidates=len(ready),joint_tolerance_candidates=sum(v['within_timing']and v['within_amplitude']for v in selected),measured_lengths=sorted({v['parameters']['length']for v in selected}),measured_resistances=sorted({v['parameters']['resistance']for v in selected}),timing_ready_resistances=sorted({v['parameters']['resistance']for v in ready}),sequence=[{k:v[k]for k in ['trial_id','model_revision','parameters','full_parameters','timing_low','timing_high','amplitude_residual','within_timing','within_amplitude']}for v in selected])
 write(out/'measured-summary.json',dict(kind='timelearner_M40_Classic_cap24_measured_search_summary',schema_version=1,actual_model_revision=a['actual_model_revision'],actual_parameters=a['actual_parameters'],reason=a['reason'],outcome=a['outcome'],measured_candidate_count=len(points),by_input=rows,logical_probes=h['producer_reported_search_probes'],applied_edits=h['producer_reported_edits'],historical_measurements_rebound_to_actual_epoch=False,new_Train=False,classification_performed=False,scientific_verdict=None))
 assert _source_snapshot(actor,q['actor_commit'])==before and file_record(source/'run-manifest.json')==q['source_manifest'];write(out/'source-after.json',before)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
 objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']}
 catalog=dict(kind='timelearner_M40_cap24_complete_training_run_analysis_source',schema_version=1,objects=objects,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],restore_policy=ALIAS_ADAPTER,all_training_run_primary_names_and_bytes_retained=True,original_source_manifest=q['source_manifest'],model_revision=q['model_revision'],data_audit_consistent=True,full_original_campaign_runtime_control_Git_publication_complete=False,source_kind='training run only, analysis projection; preflight/factor phase and outer control runtime closure still need full campaign publication',source_unchanged=True,search_report=store(out/'search-report.json',nas),measured_summary=store(out/'measured-summary.json',nas),scientific_verdict=None)
 path=out/'catalog.json';write(path,catalog);catalog_ref=store(path,nas);target=nas/'experiments/2026-11-28/M40-Classic-Rs-cap24-training-analysis-source-fr1258.json';write(target,catalog)
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=catalog_ref,measured_candidates=len(points),actual_parameters=a['actual_parameters'],summary=file_record(out/'measured-summary.json'),scope='full training run DATA audit and measured search analysis; no new model calculation or convergence claim',full_campaign_primary_publication_complete=False,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),monitor_errors=monitor_errors,scientific_verdict=None));raise
finally:
 monitor_stop.set()
 if thread is not None:thread.join(timeout=15)
 if lease is not None:registry.release(lease['token'],note='Canonical analysis subprocess closed; primary archive and original source unchanged; no new native model run')
