from pathlib import Path
import os,sys,json,subprocess,shutil,hashlib,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());root=Path('/home/user/Nmsdk');sys.path.insert(0,str(root));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 assert shutil.disk_usage('/').free>=33*1024**3
 before=_source_snapshot(root,'cc081c8c3a9f8524fdb462153a13b016bdaee8a8');write(out/'source-before.json',before);capture('before')
 native=Path('/home/user/Nmsdk-experiments/lifecycle-counters-fr493');terminal=load(native/'terminal.json');assert terminal['native_tests']==436 and terminal['all_assertions_passed']and terminal['existing_runtime_not_modified']
 rows=[]
 for name,expected_count,expected_failed in [('search',169,0),('lifecycle',191,0),('recognition',72,0),('legacy-negative',4,0)]:
  assert inspect(native/name/'process/contained')['all_processes_closed'];spec=load(native/(name+'-specification.json'));audit=audit_junit(native/name/'native.xml',spec['expected_test_ids'],full_names=True);assert audit['expected']==audit['observed']==expected_count and len(audit['failed_test_ids'])==expected_failed;assert audit==load(native/(name+'-result.json'))['inventory']
  loaded=load(native/name/'process/loaded-files.json')
  for r in loaded:
   a=file_record(native/'actual-native-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
  rows.append(dict(name=name,inventory=audit,loaded_files=len(loaded)))
 assert load(native/'source-before.json')==load(native/'source-after.json')and load(native/'prior-runtime-before.json')==load(native/'prior-runtime-after.json')
 write(out/'analysis.json',dict(original432=432,additional_negative=4,tests=436,passed=436,failed=0,rows=rows,all_native_groups_closed=True,old_runtime_unchanged=True,source_unchanged_during_original_job=True,scientific_verdict=None))
 controls=Path('/home/user/Nmsdk-experiments/lifecycle-counters-controls-fr493');assert subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()=='42b5dc64a9f2c1eb503d1c72b17c0b03780a5995';meta=out/'original-controls';meta.mkdir()
 subprocess.run(['git','-C',str(controls),'bundle','create',str(meta/'controls.bundle'),'HEAD'],check=True,capture_output=True)
 for line in subprocess.check_output(['git','-C',str(controls),'ls-files','-z']).split(b'\0'):
  if not line:continue
  name=line.decode();p=controls/name;assert p.read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name]);target=meta/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
 shutil.copyfile(c/'worker.py',out/'publisher.py');shutil.copyfile(c/'request.json',out/'publisher-request.json');subprocess.run(['git','-C',str(c),'bundle','create',str(out/'publisher-controls.bundle'),'HEAD'],check=True,capture_output=True)
 after=_source_snapshot(root,'cc081c8c3a9f8524fdb462153a13b016bdaee8a8');assert before==after;write(out/'source-after.json',after);capture('after')
 sources={('original/'+p.relative_to(native).as_posix()):p for p in native.rglob('*')if p.is_file()}
 sources.update({('publisher/'+p.relative_to(out).as_posix()):p for p in out.rglob('*')if p.is_file()and p.name not in ['worker.log']})
 bundle=create_native_bundle(sources,out/'package',deduplicate_content=True)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert(nas/'archive.root.json').is_file()
 catalog=dict(kind='timelearner_actual_relative_lifecycle_counter_matrix436_primary',schema_version=1,objects={n:store(out/'package'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],tests=436,passed=436,failed=0,rows=rows,root_commit='cc081c8c3a9f8524fdb462153a13b016bdaee8a8',source_unchanged=True,existing_runtime_unchanged=True,actual_native_loaded_bytes_verified=True,all_native_groups_closed=True,independent_primary_readback_pending=True,scientific_verdict=None)
 data=(json.dumps(catalog,indent=2)+'\n').encode();target=nas/'experiments/2026-11-27/Native-matrix436-lifecycle-counters-primary-fr590.json';assert not target.exists();target.write_bytes(data);assert target.read_bytes()==data
 write(out/'terminal.json',dict(execution='completed',validity='valid',members=len(bundle['members']),catalog_path=str(target),catalog_sha256=hashlib.sha256(data).hexdigest(),catalog_bytes=len(data),source_root_may_change_after_this_process_closes=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
