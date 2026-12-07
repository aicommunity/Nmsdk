from pathlib import Path
import sys,os,json,shutil,traceback,subprocess,pyexpat,lzma
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk')
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
out=Path('/home/user/Nmsdk-experiments/Branch-count24-and-negative10-independent-fr441');out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(stage):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));write(out/(stage+'-loaded-files.json'),rows);folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for row in rows:
  assert file_record(Path(row['path']))==row;p=folder/row['sha256']
  if not p.exists():shutil.copyfile(row['path'],p)
  v=file_record(p);assert(v['size'],v['sha256'])==(row['size'],row['sha256'])
try:
 assert shutil.disk_usage('/').free>=37*1024**3
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 source_before=_source_snapshot(Path('/home/user/Nmsdk'),'109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52');write(out/'source-before.json',source_before);capture('before');results=[]
 for key,name,count in [('Branch','Elder-Branch-Count24-closed-primary-fr440.json',1442),('negative10','Algorithm-matrix-worker4-isolated10-primary-fr433.json',640)]:
  catalog=load(nas/'experiments/2026-11-27'/name);assert catalog['members']==count;folder=out/key;folder.mkdir();package=folder/'package';package.mkdir()
  for n in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][n],nas),package/n)
  restored=restore_native_bundle(package/'bundle.json',folder/'restored',compatibility=RETAIN_ALIASES);assert restored['archive_members_verified']==count;write(folder/'restoration.json',restored);root=folder/'restored'
  if key=='Branch':
   native=root/'train-output/train/native';job=load(native/'job.json');assert job['sha256']=='0580c8ff38767eb1233182f9faff5eb8c47442d8c1a524cf329ecb27fa32f54c'
   audited=audit_execution('train',native,job);assert audited==load(root/'audit-output/full-primary-audit.json');assert audited['training_outcome']=='invalid_observation'and not audited['completed_boundary'];write(folder/'full-primary-audit.json',audited)
   assert load(root/'audit-output/source-before.json')==load(root/'audit-output/source-after.json')
   mappings=load(root/'train-output/train/process/loaded-files.json')
   for row in mappings:
    actual=file_record(root/'actual-native-loaded-bytes'/row['sha256']);assert(actual['size'],actual['sha256'])==(row['size'],row['sha256'])
   for stage in ['before','after']:
    for row in load(root/'audit-output'/(stage+'-loaded-files.json')):
     a=file_record(root/'audit-output/actual-reader-loaded-bytes'/row['sha256']);assert(a['size'],a['sha256'])==(row['size'],row['sha256'])
   summary=load(native/'train_stopped_summary.json');assert summary['reason']=='rejected_candidate_window:ambiguous'and len(summary['rejections'])==5
   row=dict(cohort=key,members=count,full_primary_audit_reproduced=True,original_native_loaded_files=len(mappings),training_outcome=audited['training_outcome'],training_reason=summary['reason'],completed_boundary=False,actual_parameters=summary['actual_parameters'],logical_groups=audited['training_audit']['logical_groups'],native_probes=audited['training_audit']['native_probes'],final_group_ids=summary['final_group_ids'],scientific_verdict=None)
  else:
   outcomes=load(root/'outcomes.json');assert outcomes['expected']==outcomes['observed']==10;ids=[]
   for case in outcomes['results']:
    leaf=case['leaf'];test_id=case['test_id'];ids.append(test_id);d=root/leaf;inventory=audit_junit(d/'native.xml',[test_id],full_names=True);assert inventory==case['result']['inventory']and inventory['failed_test_ids']==[test_id];process=load(d/'process/result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
    for record in load(d/'process/loaded-files.json'):
     a=file_record(root/'actual-loaded-bytes'/record['sha256']);assert(a['size'],a['sha256'])==(record['size'],record['sha256'])
   assert len(set(ids))==10;row=dict(cohort=key,members=count,tests=10,assertions_passed=0,assertions_failed=10,original_negative_training_preconditions_preserved=True,post_tune_operations_not_reached=True,source_catalog_inherited_mount_flag_not_evidence_of_missing_mount_in_this_cohort=True,scientific_verdict=None)
  write(folder/'analysis.json',row);results.append(row)
 capture('after');source_after=_source_snapshot(Path('/home/user/Nmsdk'),'109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52');assert source_before==source_after;write(out/'source-after.json',source_after)
 write(out/'analysis.json',dict(kind='timelearner_actual_Branch_Count24_and_negative_matrix_full_independent_readback',schema_version=1,rows=results,all_primary_members=2082,native_calculations_not_repeated=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',analysis=file_record(out/'analysis.json'),all_primary_members=2082,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
