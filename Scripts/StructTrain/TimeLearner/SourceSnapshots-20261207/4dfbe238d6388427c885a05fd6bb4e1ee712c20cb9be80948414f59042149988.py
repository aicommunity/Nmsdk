from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def write(name,v):(out/name).write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def load(p):return json.loads(p.read_bytes())
def live(z):
 try:s=Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split();return s[19]==str(z['start_ticks'])and s[0]not in('Z','X')and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']
 except FileNotFoundError:return False
registry=lease=None
try:
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 train=Path(q['training']);controls=Path(q['training_controls']);original=load(controls/'request.json');source=Path(original['source']);sys.path.insert(0,str(source))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files,source_closure
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIAS_ADAPTER,_alias
 from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
 from Scripts.StructTrain.TimeLearner.external_archive import store
 assert not live(load(train/'owner.json'))
 for phase in ['preflight','factor-preflight','train']:assert inspect(train/phase/'process/contained')['all_processes_closed']
 closed=load(train/'terminal.json');assert closed['training_outcome']=='budget_exhausted'and closed['completed_boundary']is False and closed['classification_performed']is False
 before=_source_snapshot(source,original['source_commit']);write('source-before.json',before)
 runtime=load(controls/'runtime.json');sdk=Path(original['sdk']);assert source_closure(sdk)==runtime['source_closure']
 registry=Reservations.open_existing(Path('/media/user/Data/TimeLearnerRefactor/resource-reservations.sqlite3'))
 lease=registry.reserve('M40-Classic-Rs-primary-fr852',[dict(path=str(p),access=a)for p,a in[(source,'read'),(train,'read'),(controls,'read'),(c,'read'),(out,'write')]],ttl_seconds=4500,demands=dict(slots=1,memory_bytes=24*1024**3,disk_bytes=6*1024**3));write('reservation.json',lease)
 assert shutil.disk_usage(out).free>24*1024**3
 manifest=train/'train/run-manifest.json';manifest_record=file_record(manifest)
 proof=audit_run_manifest(manifest);assert proof['run_evidence_consistent']and proof['native_execution_verified']is False
 write('full-primary-audit.json',proof)
 execution=load(train/'train/native/execution.json');summary_path=train/'train/native/train_stopped_summary.json'
 declared=next(r for r in execution['artifacts']if r['path']==summary_path.name);summary_record=file_record(summary_path)
 assert(summary_record['size'],summary_record['sha256'])==(declared['bytes'],declared['sha256'])
 summary=load(summary_path);history=summary.get('historical_summary',summary)
 selected={k:history.get(k)for k in ['kind','schema_version','outcome','reason','actual_model_revision','model_epoch','actual_parameters','references','tolerances','rejections','configuration']}
 fields=['input_index','model_revision','model_epoch','parameters','full_parameters','timing_low','timing_high','amplitude_residual','within_timing','within_amplitude','measurement_group_id','measurement_purpose','trial_id','anchor_trial_id']
 selected['candidates']=[{k:r[k]for k in fields if k in r}for r in history['candidates']]
 selected['actual_terminal']={k:summary.get(k)for k in ['actual_model_revision','model_epoch','actual_parameters','outcome','reason','terminal_selection','final_group_ids']}
 write('measured-search-projection.json',dict(kind='timelearner_audited_Classic_Rs_search_projection',schema_version=1,source_summary=summary_record,source_run_manifest=manifest_record,full_primary_audit=proof,history=selected,classification_performed=False,training_completed=False,scientific_verdict=None))
 del summary,history
 assert file_record(manifest)==manifest_record and file_record(summary_path)==summary_record
 files={};aliases=[]
 for directory,role in [(train,'training')]:
  for f in directory.rglob('*'):
   name=role+'/'+f.relative_to(directory).as_posix()
   if f.is_symlink():
    assert _alias(name)and f.is_file()and f.resolve().parent==f.parent.resolve()
    aliases.append(dict(logical_name=name,original_link=os.readlink(f),resolved_target=str(f.resolve()),sha256=file_record(f.resolve())['sha256']))
   if f.is_file():files[name]=f
 write('original-glog-aliases.json',aliases)
 control_rows=[]
 for directory,role in [(controls,'training'),(c,'analysis_publisher')]:
  assert not subprocess.check_output(['git','-C',str(directory),'status','--porcelain'])
  commit=subprocess.check_output(['git','-C',str(directory),'rev-parse','HEAD']).decode().strip()
  for name in subprocess.check_output(['git','-C',str(directory),'ls-tree','-r','--name-only','HEAD']).decode().splitlines():
   path=directory/name;assert path.read_bytes()==subprocess.check_output(['git','-C',str(directory),'show','HEAD:'+name]);files['controls/'+role+'/'+name]=path
  bundle=out/(role+'-controls.bundle');subprocess.run(['git','-C',str(directory),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);subprocess.run(['git','-C',str(directory),'bundle','verify',str(bundle)],check=True,capture_output=True);files['control-bundles/'+role+'.bundle']=bundle;control_rows.append(dict(role=role,commit=commit,exact_tracked_bytes=True))
 for f in (source/'Scripts/StructTrain/TimeLearner').glob('*.py'):files['reader-code/'+f.name]=f
 loaded=loaded_process_files(os.getpid(),Path(sys.executable));write('loaded-files.json',loaded)
 for record in loaded:
  path=Path(record['path']);assert file_record(path)==record;files['actual-reader-loaded-bytes/'+record['sha256']]=path
 assert _source_snapshot(source,original['source_commit'])==before and source_closure(sdk)==runtime['source_closure'];write('source-after.json',before)
 for f in out.iterdir():
  if f.is_file()and f.name!='worker.log':files['analysis/'+f.name]=f
 assert sum(f.stat().st_size for f in files.values())<6*1024**3
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 closure=verify_pipeline_archive(out/'packed/primary.tar.xz',packed,maximum_bytes=6*1024**3,compatibility=ALIAS_ADAPTER);write('archive-closure.json',closure)
 nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']==str(nas)
 catalog=dict(kind='Classic_tip_resistance_cold_train_complete_primary_and_audit',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},source_run_manifest=manifest_record,actual_model_revision=execution['model_revision'],training_outcome=execution['training_outcome'],completed_boundary=False,measured_search_projection=store(out/'measured-search-projection.json',nas),controls=control_rows,original_glog_aliases=aliases,production_run_inventory=closure,independent_readback_pending=True,classification_performed=False,new_Train=False,scientific_verdict=None)
 target=nas/'experiments/2026-11-28/M40-Classic-Rs-cold-primary-fr852.json';assert not target.exists();target.write_bytes((json.dumps(catalog,indent=2,allow_nan=False)+'\n').encode());reference=store(target,nas)
 write('terminal.json',dict(execution='completed',validity='valid',catalog=file_record(target),catalog_reference=reference,members=len(packed['members']),training_outcome=execution['training_outcome'],completed_boundary=False,model_revision=execution['model_revision'],full_primary_reaudited=True,independent_readback_pending=True,classification_performed=False,new_Train=False,scientific_verdict=None))
except BaseException as error:write('failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Original closed Classic Rs primary audit/archive; scientific Train not repeated')
