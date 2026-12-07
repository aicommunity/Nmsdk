from pathlib import Path
import os,sys,json,subprocess,shutil,hashlib,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));directory=out/'actual-reader-loaded-bytes';directory.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=directory/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalog_path=nas/'experiments/2026-11-27/Native-matrix436-new-SDK-primary-fr491.json';raw=catalog_path.read_bytes();assert len(raw)==3106 and hashlib.sha256(raw).hexdigest()=='dc93e8a08df04e708d663f17077a1fb3ce08026651f8845d9871dd51660699c2';catalog=json.loads(raw)
 assert catalog['tests']==436 and catalog['passed']==430 and catalog['failed']==6 and catalog['members']==4458;assert shutil.disk_usage(out).free>catalog['expanded_bytes']+2*1024**3
 original_bundle=resolve(catalog['objects']['bundle.json'],nas);primary=resolve(catalog['objects']['primary.tar.xz'],nas)
 local=out/'bundle';local.mkdir();bundle=local/'bundle.json';shutil.copyfile(original_bundle,bundle);write(local/'primary.tar.xz.archive.json',catalog['objects']['primary.tar.xz']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(nas)
 assert file_record(bundle)['sha256']==catalog['objects']['bundle.json']['sha256']
 predecessor=Path('/home/user/Nmsdk-experiments/matrix436-independent-fr497/failure.json');assert predecessor.is_file();write(out/'predecessor-failure.json',load(predecessor))
 restored=restore_native_bundle(bundle,out/'restored');assert restored['archive_members_verified']==4458
 root=out/'restored/original';rows=[]
 for name,count,failures in [('search',169,0),('lifecycle',191,6),('recognition',72,0),('legacy-negative',4,0)]:
  spec=load(root/(name+'-specification.json'));audit=audit_junit(root/name/'native.xml',spec['expected_test_ids'],full_names=True);assert audit['expected']==audit['observed']==count and len(audit['failed_test_ids'])==failures and audit==load(root/(name+'-result.json'))['inventory']
  for r in load(root/name/'process/loaded-files.json'):
   a=file_record(root/'actual-native-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
  rows.append(dict(name=name,inventory=audit))
 assert load(root/'source-before.json')==load(root/'source-after.json')and load(root/'prior-runtime-before.json')==load(root/'prior-runtime-after.json')
 controls=out/'restored/publisher/original-controls';git=out/'original-controls.git';subprocess.run(['git','init','--bare',str(git)],check=True,capture_output=True);subprocess.run(['git','-C',str(git),'fetch',str(controls/'controls.bundle'),'HEAD:refs/heads/accepted'],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(git),'rev-parse','accepted']).decode().strip()=='d7116aad7590bcbe3a07e71de77e49d098019e58'
 for item in subprocess.check_output(['git','-C',str(git),'ls-tree','-r','--name-only','accepted']).decode().splitlines():assert(controls/item).read_bytes()==subprocess.check_output(['git','-C',str(git),'show','accepted:'+item])
 after=_source_snapshot(source,q['source_commit']);assert before==after;write(out/'source-after.json',after);capture('after')
 write(out/'analysis.json',dict(kind='actual_matrix436_full_independent_primary_readback',schema_version=1,source_catalog=q['catalog'],members=4458,tests=436,passed=430,failed=6,rows=rows,actual_native_loaded_bytes_verified=True,original_controls_Git_verified=True,source_before_after_equal=True,old_runtime_before_after_equal=True,original_native_ownership_not_reattested=True,new_native_computation=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',validity='valid',members=4458,tests=436,passed=430,failed=6,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
