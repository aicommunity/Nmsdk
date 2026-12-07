from pathlib import Path
import sys,os,json,hashlib,subprocess,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());sys.path.insert(0,q['actor']);out=Path(q['output']);out.mkdir()
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 root=Path(q['source']);terminal=load(root/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid';z=load(root/'owner.json')
 try:live=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
 except OSError:live=False
 assert not live and inspect(root/'gate/process/contained')['all_processes_closed'];assert load(root/'source-before.json')==load(root/'source-after.json')and load(root/'sdk-before.json')==load(root/'sdk-after.json');spec=load(root/'gate.json');audit=audit_junit(root/'gate/native.xml',spec['expected_test_ids'],full_names=True);assert audit['observed']==8 and audit['assertion_status']=='passed';assert load(root/'python-tests.json')==dict(tests=8,errors=0,failures=0,skipped=0,passed=True);write(out/'audit.json',audit)
 files={};aliases=[]
 for p in root.rglob('*'):
  if p.is_symlink():
   link=os.readlink(p);target=p.parent/link;assert p.name in ALIASES and p.parent.name=='EventsLog'and Path(link).name==link and '.log.'+p.name.split('.')[-1]+'.'in link and target.is_file()and not target.is_symlink()and target.parent.resolve(strict=True)==p.parent and p.resolve(strict=True)==target
   aliases.append(dict(path=p.relative_to(root).as_posix(),link_text=link,target=target.relative_to(root).as_posix(),archive_retains_regular_bytes=True,symlink_not_recreated=True))
  if p.is_file():files['gate/'+p.relative_to(root).as_posix()]=p
 write(out/'alias-records.json',aliases);files['alias-records.json']=out/'alias-records.json'
 for name,path in [('failure.json','/home/user/Nmsdk-experiments/shared-sdk-identity-publish-fr557/failure.json'),('worker.py','/home/user/Nmsdk-experiments/shared-sdk-identity-publish-controls-fr557/worker.py'),('request.json','/home/user/Nmsdk-experiments/shared-sdk-identity-publish-controls-fr557/request.json')]:files['previous-publication-refusal/'+name]=Path(path)
 controls=Path(q['controls']);assert subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()==q['controls_commit']
 for name in subprocess.check_output(['git','-C',str(controls),'ls-files','-z']).split(b'\0'):
  if name:
   name=name.decode();assert(controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name]);files['controls/'+name]=controls/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;files['publisher.py']=c/'worker.py';files['publisher-request.json']=c/'request.json';files['audit.json']=out/'audit.json';packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalog=dict(kind='actual_shared_SDK_reader_and_native_identity_observer_evidence',schema_version=1,objects={n:store(out/'packed'/n,nas)for n in['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],python_tests=8,native_tests=8,controls_commit=q['controls_commit'],source_commit=load(controls/'request.json')['actor_commit'],identity_cost=terminal['identity_cost'],source_and_runtime_frozen=True,production_same_tree_native_roundtrip_executed=False,independent_restore_pending=True,auxiliary_publisher_loaded_map='unknown',scientific_verdict=None);target=nas/'experiments/2026-11-27/SharedSDK8-Identity8-primary-fr559.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
