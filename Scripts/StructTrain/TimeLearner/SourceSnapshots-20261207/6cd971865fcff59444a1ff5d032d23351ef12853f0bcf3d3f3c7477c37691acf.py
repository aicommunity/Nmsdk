from pathlib import Path
import os,sys,json,hashlib,subprocess,base64,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
j='Elder-bundle-metadata-20-and-publication-recovery-proof-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir();I=D/'inputs';I.mkdir()
s="from pathlib import Path\nimport json,base64,hashlib\np=Path('D:/Projects/TimeLearnerWorker/readbacks/win8-bundle-inventory-capture-gate-20261201-r2/test-report.json');raw=p.read_bytes();print(json.dumps(dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())))"
r=remote('Win8-metadata20-exact-test-report-20261201','8',s,'C:/Python313/python.exe');raw=base64.b64decode(r['base64'],validate=True);assert hashlib.sha256(raw).hexdigest()==r['sha256']=='cb87cb940c67a72f6ef5c6f82b82b9ab0cfc2d0cd76918c1332ddbd646b25656';(I/'Win8-test-report.json').write_bytes(raw)
old=T/'win8-bundle-inventory-capture-gate-20261201-r2-controls';packet=I/'Win8-test-controls.bundle';subprocess.run(['git','-C',str(old),'bundle','create',str(packet),'HEAD'],check=True,capture_output=True);head=subprocess.check_output(['git','-C',str(old),'rev-parse','HEAD']).decode().strip();assert head=='ee181a8800d07362ddeda5ab778538b839048068'
for name in ['worker.py','request.json','test-runner.py','launch.json','start-hidden-python-task.ps1']:(I/('Win8-'+name)).write_bytes((old/name).read_bytes())
(I/'Root-73e87-Python.pack').write_bytes((T/'TimeLearner-bundle-inventory-Python-73e87-20261201.pack').read_bytes());(I/'Root-73e87-source-pack-proof.json').write_bytes((T/'TimeLearner-bundle-inventory-Python-pack-proof-20261201.json').read_bytes());(I/'Elder-r6-child-failure-kernel-observation.json').write_bytes((T/'tl-cycle-Elder-r6-memory-diagnostics-20261201-20261130.json').read_bytes())
w=r'''from pathlib import Path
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
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,unit='timelearner-'+j,base='/home/user/timelearner-refactor',actor='/home/user/timelearner-refactor/operators/generated-json-197819aee79e-20261201',actor_commit='197819aee79ee153cdc8bc8c30cd8ce62ef6c8d5',archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',recovery='Elder-ClassicRs-candidate-88-observations-full-primary-20261201-publication-r2',recovery_catalogue_sha256='c339bf39b831f8514180315f196d32c97fec40f19ee0faf039860fb2427e2feb',recovery_control_commit='b62c4578f5130b7030ed2854f9a66dc6873ec722',failed_gate='Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r6',tested_root_commit='73e87d5da9ea390af4a319f52c2346dedad68294',test_control_commit=head,inputs={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in I.iterdir()},worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(json.dumps(control_dispatch('11',q['base'],j,D,memory=2*1024**3,wall=3600),indent=2))
