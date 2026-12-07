from pathlib import Path
import sys,os,json,shutil,traceback,hashlib,pyexpat,lzma,subprocess
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk')
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
out=Path('/home/user/Nmsdk-experiments/Algorithm-matrix-independent-fr424');out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;nas=Path('/mnt/nmsdk-structtrain-archive')
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
def capture(stage):
 records=loaded_process_files(os.getpid(),Path(sys.executable));write(out/(stage+'-loaded-files.json'),records);folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for record in records:
  p=Path(record['path']);assert file_record(p)==record;target=folder/record['sha256']
  if not target.exists():shutil.copyfile(p,target)
  observed=file_record(target);assert(observed['size'],observed['sha256'])==(record['size'],record['sha256'])
 return records
try:
 assert shutil.disk_usage('/').free>41*1024**3;write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));capture('before');rows=[];contexts={}
 for key,name,expected_members,expected_tests in [('combined432','Algorithm-matrix-worker4-combined432-primary-fr418.json',3320,432),('isolated14','Algorithm-matrix-worker4-isolated14-primary-fr418.json',1300,14)]:
  cp=nas/'experiments/2026-11-27'/name;catalog=load(cp);assert catalog['members']==expected_members and catalog['tests']==expected_tests;d=out/key;d.mkdir();package=d/'package';package.mkdir()
  for n in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][n],nas),package/n)
  result=restore_native_bundle(package/'bundle.json',d/'restored',compatibility=RETAIN_ALIASES);assert result['archive_members_verified']==expected_members;write(d/'restoration.json',result);root=d/'restored';phases=[];unique_ids=[];failed=[]
  if key=='combined432':
   spec=load(root/'controls/request.json');definitions=[dict(leaf=p['name'],ids=p['expected_test_ids'])for p in spec['partitions']];assert load(root/'source-before.json')==load(root/'source-after.json');runtime=load(root/'runtime.json');assert file_record(root/'runtime/Test_PulseLib_StorageComponents')['sha256']==runtime['executable']['sha256'];assert sum(len(p['ids'])for p in definitions)==432
  else:
   spec=load(root/'controls/request.json');definitions=[dict(leaf=r['leaf'],ids=[r['test_id']])for r in load(root/'outcomes.json')['results']];runtime=load(root/'runtime.json');assert runtime==contexts['combined432']['runtime'];assert len(definitions)==14
  for phase in definitions:
   leaf=phase['leaf'];ids=phase['ids'];directory=root/leaf;gate=load(directory/'specification.json');assert gate['expected_test_ids']==ids;inventory=audit_junit(directory/'native.xml',ids,full_names=True);stored=load(root/(leaf+'-result.json'));assert stored['inventory']==inventory and stored['validity']=='valid';process=load(directory/'process/result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured';mappings=load(directory/'process/loaded-files.json');assert mappings
   for r in mappings:
    a=file_record(root/'actual-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
   phases.append(dict(leaf=leaf,tests=len(ids),failed_test_ids=inventory['failed_test_ids'],JUnit=file_record(directory/'native.xml'),actual_loaded_files=len(mappings)));unique_ids.extend(ids);failed.extend(inventory['failed_test_ids'])
  assert len(unique_ids)==len(set(unique_ids))==expected_tests
  if key=='combined432':assert len(failed)==24
  else:assert not failed and set(unique_ids)==set(load(contexts['combined432']['root']/'lifecycle-result.json')['inventory']['failed_test_ids'])
  row=dict(cohort=key,source_catalog=dict(relative_path=str(cp.relative_to(nas)),bytes=cp.stat().st_size,sha256=hashlib.sha256(cp.read_bytes()).hexdigest()),source_members=expected_members,tests=expected_tests,failed=len(failed),failed_test_ids=failed,phases=phases,all_members_and_actual_loaded_bytes_verified=True,archived_native_closure_receipts_verified=True,original_process_ownership_not_reattested=True,scientific_verdict=None);write(d/'analysis.json',row);rows.append(row);contexts[key]=dict(root=root,runtime=runtime)
 write(out/'analysis.json',dict(kind='timelearner_native_matrix_complete_primary_independent_readback',schema_version=1,rows=rows,original_failed_tests=24,manual_lifetime_isolated14_passed=True,recognition_preconditions10_unresolved=True,all_primary_members=4620,all_actual_loaded_bytes_verified=True,native_tests_not_repeated=True,new_scientific_training=False,scientific_verdict=None));capture('after');write(out/'terminal.json',dict(execution='completed',analysis=file_record(out/'analysis.json'),original_tests=432,original_failed=24,isolated_manual_passed=14,recognition_preconditions_unresolved=10,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
