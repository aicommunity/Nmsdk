from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,shutil,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D,AR=map(Path,[q[k]for k in('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/component16-readers'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize,store_data2
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
def write(n,v):return write_json_record(O/n,v,output_root=O)
def req(v,r):
 if not v:raise ValueError(r)
p=d=l=dl=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'component_reader_worker_changed')
 req(shutil.disk_usage(B).free>=32*1024**3+64*1024**2,'component_reader_admission')
 before=_source_snapshot(A,q['actor_commit']);p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry'])
 l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(AR,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
 dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in(W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=128*1024**2));write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 catalogue_path=resolve(q['catalogue'],AR,data_root=D);cat=json.loads(catalogue_path.read_bytes());req(cat['kind']=='timelearner_direct_component16_primary'and cat['members']==279,'component_reader_catalogue_scope')
 src=W/'primary';src.mkdir()
 for name in('bundle.json','primary.tar.xz'):materialize(cat['objects'][name],src/name,AR,data_root=D)
 restored=W/'restored';restoration=restore_native_bundle(src/'bundle.json',restored)
 req(len(json.loads((src/'bundle.json').read_bytes())['members'])==279,'component_reader_member_count')
 proof=json.loads((restored/'recovery-results/recovery-proof.json').read_bytes());expected=dict(tests=16,failures=0,errors=0,disabled=0,skipped=0);req(proof['tests']==expected and not proof['new_Train'] and proof['new_CMake_calls']==proof['new_test_executions']==0,'component_reader_original_proof')
 totals={k:0 for k in expected}
 xmls=list((restored/'original-results/gtest').glob('*.xml'));req(len(xmls)==2,'component_reader_XML_count')
 for path in xmls:
  root=ET.parse(path).getroot()
  for k in totals:totals[k]+=int(root.attrib.get(k,0))
  totals['skipped']+=len(root.findall('.//testcase/skipped'))
 req(totals==expected,'component_reader_XML_counters')
 dep=json.loads((restored/'original-controls/dependency.json').read_bytes());actual={}
 for path in (restored/'dependency-GTest-source').rglob('*'):
  if path.is_file():raw=path.read_bytes();actual[path.relative_to(restored/'dependency-GTest-source').as_posix()]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 req(actual==dep['files'] and len(actual)==242,'component_reader_dependency_bytes')
 gitdir=O/'Git-verifier';gitdir.mkdir();subprocess.run(['git','init','-q',str(gitdir)],check=True,capture_output=True)
 bundle=restored/'Git-controls/original-controls.bundle';result=subprocess.run(['git','-C',str(gitdir),'bundle','verify',str(bundle)],capture_output=True,timeout=60);req(result.returncode==0,'component_reader_control_bundle:'+result.stderr.decode(errors='replace'))
 req(_source_snapshot(A,q['actor_commit'])==before,'component_reader_actor_changed')
 req(_allocated_output_bytes(O)<=64*1024**2 and _allocated_output_bytes(W)<=128*1024**2 and shutil.disk_usage(B).free>=32*1024**3,'component_reader_output_bounds')
 receipt=dict(kind='timelearner_direct_component16_independent_primary_reader',schema_version=1,execution='completed',catalogue=q['catalogue'],restoration=restoration,members=279,expanded_bytes=cat['expanded_bytes'],tests=totals,source_commits=proof['source_commits'],GTest_source_files=242,GTest_source_bytes=dep['source_bytes'],exact_GTest_source_restored=True,upstream_GTest_Git_integrity_attested=False,original_failure_preserved=True,original_paths_required=False,new_CMake_calls=0,new_test_executions=0,new_Train=False,scientific_verdict=None)
 write('receipt.json',receipt);ref=store_data2(O/'receipt.json',D);resolve(ref,data_root=D);write('terminal.json',dict(execution='completed',validity='independent_all279_source_bytes_and_original16_XML',receipt=ref,new_Native_model_calls=0,new_test_executions=0,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if dl:d.release(dl['token'],note='Independent component16 archive bytes/source/result verification ended; no tests repeated.')
 if l:p.release(l['token'],note='No Native or test executions; all inputs restored from external objects.')
