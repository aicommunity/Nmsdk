from pathlib import Path
import os,sys,json,hashlib,traceback,gc,csv
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A=Path(q['base']),Path(q['actor']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'reader.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.inhibition_modes import scientific_matrix,audit_initial_state,audit_binding_only_pair
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.stock_gen_psi_matrix import _waveform_metrics
pool=disk=lease=dl=None

def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def write(p,v):return write_json_record(p,v,output_root=O)

try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'inhibition_primary_worker_changed')
 before=_source_snapshot(A,q['actor_commit']);D=_data_root(q['data_root']);W=Path(q['primary_source']);M=Path(q['metadata_source'])
 require(W.is_relative_to(D)and file_record(W/'accepted-gate.json')==q['accepted_gate'],'inhibition_primary_source_or_gate_changed')
 old=load(M/'terminal.json');require(old['execution']=='completed'and old['all_Native_groups_closed']and old['result']['native_calls']==60,'inhibition_primary_original_not_accepted')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(W,'read'),(M,'read'),(O,'write')]],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=2*1024**3))
 dl=disk.reserve(q['job_id'],[dict(path=str(D/'archive'),access='write')],ttl_seconds=1800,demands=dict(disk_bytes=256*1024**2))
 write(O/'reservations.json',dict(main=lease,shared=dl));write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 files={};records={};aliases={}
 for label,root in [('gate',W),('gate-controller',M)]:
  for folder,children,names in os.walk(root,followlinks=False):
   require(not any((Path(folder)/n).is_symlink()for n in children),'inhibition_primary_directory_alias')
   for n in names:
    p=Path(folder)/n;name=label+'/'+p.relative_to(root).as_posix()
    if p.is_symlink():
     target=p.resolve(strict=True);require(n in {'NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'}and target.is_relative_to(root)and target.is_file(),'inhibition_primary_unexpected_alias')
     aliases[name]=dict(source_link=os.readlink(p),target_relative=target.relative_to(root).as_posix());files[name]=target
    else:require(p.is_file(),'inhibition_primary_special_file');files[name]=p
    records[str(files[name])]=file_record(files[name])
 require(sum(v['size']for v in records.values())<=768*1024**2,'inhibition_primary_expanded_input_bound')
 write(O/'aliases.json',aliases);files['archive-metadata/aliases.json']=O/'aliases.json'
 for name in ('gate-controls.bundle','declaration-controls.bundle','declaration-terminal.json'):
  files['source-controls/'+name]=C/name
 bundle=create_native_bundle(files,O/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
 require(all(file_record(Path(p))==r for p,r in records.items()),'inhibition_primary_sources_changed')
 restored=restore_native_bundle(O/'primary/bundle.json',O/'restored',compatibility='retain-regular-glog-aliases-v1')
 write(O/'restoration.json',restored)
 R=O/'restored/gate';gate=load(R/'accepted-gate.json');source=A/'Scripts/StructTrain/TimeLearner/specs/structural-inhibition-m4';plan=load(source/'matrix.json')
 jobs,_=scientific_matrix({k:load(source/v)for k,v in plan['source_files'].items()},plan['run_prefix']);require(gate['case_job_sha256']==plan['case_job_sha256'],'inhibition_primary_declared_population_changed')
 count=0
 for P in sorted(R.iterdir()):
  if not P.is_dir()or not(P/'run-manifest.json').is_file():continue
  job=load(P/'input/job.json');mode=load(P/'run-manifest.json')['operation'];require(mode in ('preflight','probe'),'inhibition_primary_unexpected_operation')
  audit_execution(mode,P/'native',job)
  result=load(P/'process/result.json');require(result['execution']=='completed'and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured','inhibition_primary_original_native_not_closed_or_captured');count+=1;gc.collect()
 require(count==60,'inhibition_primary_expected60_actual_jobs')
 states={};readbacks={}
 for case_id,job in jobs.items():
  state=load(R/('preflight-'+case_id)/'native/initial-state.json');variant='Preinh2_5'if'-Preinh2_5-'in case_id else'Gen'
  readbacks[case_id]=audit_initial_state(job,state,variant);states[case_id]=state
 require(readbacks==gate['preflights'],'inhibition_primary_preflight_readbacks_differ')
 effects={}
 for case_id in gate['effects']:
  state=load(R/('unwired-'+case_id)/'native/initial-state.json');pair=audit_binding_only_pair(jobs[case_id],states[case_id],state);data={}
  for label in ('enabled','unwired'):
   for repeat in range(2):
    with(R/('response-'+case_id+'-'+label+'-'+str(repeat))/'native/probe_trial_1.csv').open(newline='',encoding='utf8')as f:rows=list(csv.reader(f))
    data[label,repeat]=[[float(v)for v in row]for row in rows[1:]]
  metrics=_waveform_metrics(data['unwired',0],data['enabled',0],data['enabled',1],data['unwired',1]);require(pair==gate['effects'][case_id]['pair']and metrics==gate['effects'][case_id]['waveform']and metrics['numerical_response_difference'],'inhibition_primary_effect_or_binding_differ:'+case_id);effects[case_id]=metrics
 require(len(effects)==8,'inhibition_primary_expected8_effects')
 write(O/'independent-reader.json',dict(execution='completed',validity='valid',native_artifact_audits=60,effective_model_readbacks=20,matched_binding_and_waveform_comparisons=8,effects=effects,new_Native_calls=0,kernel_closure='original recorded group evidence; not a Worker4 kernel re-observation',scientific_verdict=None))
 objects={n:store_data2(O/'primary'/n,D)for n in ('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 catalogue=dict(kind='timelearner_inhibition_graph20_response32_primary',schema_version=1,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],gate_source_record=q['accepted_gate'],reader=file_record(O/'independent-reader.json'),source_controls=q['source_controls'],Native_calls=60,new_Native_calls=0,scientific_Train_added=False,scientific_verdict=None)
 write(O/'catalogue.json',catalogue);catalogue_ref=store_data2(O/'catalogue.json',D)
 require(_source_snapshot(A,q['actor_commit'])==before,'inhibition_primary_reader_source_changed')
 write(O/'terminal.json',dict(execution='completed',validity='valid',catalogue=catalogue_ref,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(O/'primary/primary.tar.xz').stat().st_size,independent_reader=file_record(O/'independent-reader.json'),new_Native_calls=0,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 if dl is not None:disk.release(dl['token'],note='Finite inhibition gate archive and independent read ended; no Native')
 if lease is not None:pool.release(lease['token'],note='Finite inhibition gate archive and independent read ended; no Native')
