from pathlib import Path
import os,sys,json,hashlib,time,subprocess,shutil,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc=map(Path,[q[k]for k in ['base','actor','archive']]);M=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def require(v,why):
 if not v:raise RuntimeError(why)
def load(p):return json.loads(p.read_bytes())
def write(p,v,root=None):return write_json_record(p,v,output_root=M if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not M.exists(),'new_owned_proof_archive_required');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'canonical_marker_changed');require(shutil.disk_usage(B).free>=2*1024**3+64*1024**2 and shutil.disk_usage(arc).free>=8*1024**3+64*1024**2,'proof_disk_admission')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');pubpool=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');recovery=B/'readbacks'/q['recovery'];controls=B/'requests'/q['recovery'];failed=B/'readbacks'/(q['failed_gate']+'-prepare');resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(controls,'read'),(recovery,'read'),(failed,'read'),(M,'write')]]);lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2));pub=None;M.mkdir();before=_source_snapshot(A,q['actor_commit'])
try:
 write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));pub=pubpool.reserve(q['job_id']+'-canonical',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=64*1024**2));files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for name,rec in q['inputs'].items():
  p=C/'inputs'/name;actual=file_record(p);require(actual['size']==rec['bytes']and actual['sha256']==rec['sha256'],'declared_proof_input_changed');files['inputs/'+name]=p
 require(load(C/'inputs/Win8-test-report.json')['testsRun']==20 and load(C/'inputs/Win8-test-report.json')['skipped']==0,'twenty_actual_tests_required');r=load(recovery/'terminal.json');require(r['execution']=='completed' and r['catalogue']['sha256']==q['recovery_catalogue_sha256'],'published_recovery_required')
 for root,prefix in[(controls,'recovery-controls'),(recovery,'recovery-results'),(failed,'failed-r6-prepare')]:
  for p in root.iterdir():
   if p.is_file()and p.name!='.git':files[prefix+'/'+p.name]=p
 bundle=M/'recovery-controls.bundle';subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);require(subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()==q['recovery_control_commit'],'recovery_control_commit_changed');files['recovery-Git/controls.bundle']=bundle;body=create_native_bundle(files,M/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require(shutil.disk_usage(B).free>=2*1024**3 and _source_snapshot(A,q['actor_commit'])==before,'proof_source_or_disk_changed');receipt=dict(kind='timelearner_bundle_inventory_20_test_and_88_publication_recovery_proof',schema_version=1,bundle=store(M/'bundle/bundle.json',arc),primary=store(M/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],testsRun=20,skipped=0,errors=0,failures=0,test_platform='Windows .8 Python 3.13.5',tested_root_commit=q['tested_root_commit'],test_control_commit=q['test_control_commit'],recovery_catalogue=r['catalogue'],source_archiver_code='197819aee79ee153cdc8bc8c30cd8ce62ef6c8d5',new_Native_calls=0,Linux_CIFS_candidate_tests_not_claimed=True,failed_r6_gate_retained=True,scientific_verdict=None);catalogue=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(M/'terminal.json',dict(execution='completed',catalogue=catalogue,receipt=receipt))
except BaseException as e:write(M/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_Native_calls=True));raise
finally:
 if pub:pubpool.release(pub['token'],note='Compact code/test/recovery provenance published; no model calls.')
 pool.release(lease['token'],note='Compact code/test/recovery provenance task closed.')
