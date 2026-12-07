from pathlib import Path
import sys,os,json,time,traceback,shutil,hashlib
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-operators/shared-archive-fr413')
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
c=Path(__file__).resolve().parent;spec=json.loads((c/'request.json').read_bytes());out=Path(spec['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
def live(z):
 try:return Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
 except OSError:return False
try:
 nas=Path(spec['archive']);marker=load(nas/'archive.root.json');assert marker['kind']=='nmsdk_structtrain_external_experiment_archive'and marker['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';assert not nas.is_symlink();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')));results=[];deadline=time.monotonic()+43200
 for row in spec['sources']:
  source=Path(row['output']);owner=load(source/'owner.json')
  while live(owner):assert time.monotonic()<deadline,'source_closure_wait_timeout';time.sleep(20)
  assert shutil.disk_usage(nas).free>16*1024**3
  if row['kind']=='combined432':
   original=load(source/'declaration.json');phases=[p['name']for p in original['partitions']];counts=[len(p['expected_test_ids'])for p in original['partitions']];assert sum(counts)==432;outcomes=load(source/'suite-outcomes.json');assert outcomes['total_tests']==432 and load(source/'source-before.json')==load(source/'source-after.json');groups=[source/p for p in phases]
  else:
   original=load(Path(row['controls'])/'request.json');outcomes=load(source/'outcomes.json');assert outcomes['expected']==outcomes['observed']==14;groups=[source/p['leaf']for p in outcomes['results']];counts=[1]*14
  for group,count in zip(groups,counts):
   assert inspect(group/'process/contained')['all_processes_closed'];r=load(group/'result.json')if row['kind']=='combined432'else load(source/(group.name+'-result.json'));assert r['validity']=='valid'and r['inventory']['expected']==r['inventory']['observed']==count;process=load(group/'process/result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
  pack=source/'packed';bundle=load(pack/'bundle.json');a=file_record(pack/'primary.tar.xz');assert(a['size'],a['sha256'])==(bundle['archive_bytes'],bundle['archive_sha256'])
  objects={n:store(pack/n,nas)for n in ['bundle.json','primary.tar.xz']}
  metadata={n:store(source/n,nas)for n in ['failure.json','terminal.json','producer-result.json','suite-outcomes.json','outcomes.json']if(source/n).is_file()}
  catalog=dict(kind='timelearner_worker4_completed_native_matrix_primary',schema_version=1,cohort=row['kind'],objects=objects,metadata=metadata,members=len(bundle['members']),tests=sum(counts),outcomes=outcomes,all_native_groups_closed=True,assertion_failures_preserved=True,source_or_runtime_not_modified=True,archive_path=str(nas),canonical_archive_root=marker['authoritative_root'],prior_expected_mount_was_missing=True,publication_does_not_repeat_native_tests=True,complete_primary_independent_readback_pending=True,scientific_verdict=None);cp=nas/'experiments/2026-11-27'/row['catalog'];content=(json.dumps(catalog,indent=2,allow_nan=False)+chr(10)).encode();assert not cp.exists();cp.write_bytes(content);assert cp.read_bytes()==content;r=dict(catalog=dict(path=str(cp),size=len(content),sha256=hashlib.sha256(content).hexdigest()),tests=sum(counts),cohort=row['kind']);results.append(r);write(out/(row['kind']+'-published.json'),r)
 write(out/'terminal.json',dict(execution='completed',results=results,complete_primary_independent_readback_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
