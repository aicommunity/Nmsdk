from pathlib import Path
import sys,os,json,subprocess,shutil,hashlib,traceback,time
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,audit_run_manifest
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def rec(p,raw):return dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');root=Path(q['gate_output']);controls=Path(q['gate_controls']);terminal=load(root/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['tests']==dict(tests=15,failures=0,errors=0,skipped=0)
 identity=load(root/'owner.json')
 try:live=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==identity['boot_id']and Path('/proc',str(identity['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(identity['start_ticks'])
 except OSError:live=False
 assert not live and terminal['actual_original_projection_and_source_binding']==q['production_consumers_exercised']and terminal['old_production_KeyError_reproduced']==q['production_consumers_exercised'];files={}
 for label,folder in [('gate',root),('gate-controls',controls)]:
  for path in folder.rglob('*'):
   if path.is_file()and not any(part in ['.git','packed','evidence']for part in path.relative_to(folder).parts):files[label+'/'+path.relative_to(folder).as_posix()]=path
 commit=subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip();assert commit==q['gate_controls_commit']
 for raw in subprocess.check_output(['git','-C',str(controls),'ls-files','-z']).split(b'\0'):
  if raw:
   name=raw.decode();assert(controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name])
 bundle=out/'gate-controls.bundle';subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['gate-controls.bundle']=bundle;assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);capture('after');write(out/'analysis.json',dict(kind='actual_audited_training_source_identity_regression',tests=terminal['tests'],source_commit=q['source_commit'],gate_controls_commit=commit,actual_production_consumers=q['production_consumers_exercised'],original_KeyError_reproduced=q['production_consumers_exercised'],original_gate_terminal=terminal,original_native_training_not_repeated=True,full_shared_source_pipeline_not_exercised=True,scientific_verdict=None))
 for path in out.rglob('*'):
  if path.is_file()and path!=out/'worker.log':files['publisher/'+path.relative_to(out).as_posix()]=path
 for name in ['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 bundle=out/'publisher-controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['publisher-controls.bundle']=bundle;packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalog=dict(kind='actual_audited_training_source_identity_regression_complete_evidence',schema_version=1,objects={name:store(out/'packed'/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=load(out/'analysis.json'),independent_readback_pending=True,scientific_verdict=None);target=nas/('experiments/2026-11-27/'+q['catalog_name']);assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=rec(target,raw),members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
