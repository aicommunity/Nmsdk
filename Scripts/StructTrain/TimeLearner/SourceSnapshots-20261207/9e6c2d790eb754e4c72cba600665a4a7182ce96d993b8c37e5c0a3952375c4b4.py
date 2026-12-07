from pathlib import Path
import os,sys,json,subprocess,hashlib,time,traceback,shutil,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A=Path(q['base']),Path(q['actor']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.git_source_restore import selected
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
def write(name,value):return write_json_record(O/name,value,output_root=O)
def req(v,r):
 if not v:raise ValueError(r)
pool=disk=lease=dl=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'recovery_worker_changed')
 old=q['source_job'];SC=B/'requests'/old;SO=B/'readbacks'/old;W=B/'validation-sources'/old
 sq=json.loads((SC/'request.json').read_bytes());failure=json.loads((SO/'failure.json').read_bytes())
 req(".gitattributes" in failure['traceback'] and failure['reason']=="FileNotFoundError(2, 'No such file or directory')",'recovery_not_declared_postcheck_failure')
 state=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','--user','show',sq['unit']+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True).splitlines())
 req(state['MainPID']=='0' and state['ActiveState'] in ('inactive','failed') and state['InvocationID'] in ('','5b522cd07dd644639734c782c0fbbe99'),'recovery_original_owner_live_or_changed')
 cg=Path('/sys/fs/cgroup')/'user.slice/user-1000.slice/user@1000.service/app.slice'/(sq['unit']+'.service')
 req(not cg.exists() or 'populated 0' in (cg/'cgroup.events').read_text(),'recovery_original_descendants_live')
 req(shutil.disk_usage(B).free>=int(1.5*1024**3)+16*1024**2,'recovery_disk_admission')
 before=_source_snapshot(A,q['actor_commit']);DATA=Path(q['data_root'])
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 prior=B/'readbacks'/'Elder-final-direct-PostTune-GUI16-postcheck-recovery-primary-20261205-r1'
 lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(SC,'read'),(SO,'read'),(W,'read'),(O,'write'),(Path(q['dependency_root']),'read'),(prior,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=16*1024**2))
 dl=disk.reserve(q['job_id'],[dict(path=str(DATA/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=32*1024**2))
 write('reservations.json',dict(main=lease,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 files={};verified=[]
 for name,destination in [('root','source'),('PulseLib','source/Libraries/Nmsdk-PulseLib'),('Rdk','source/Rdk')]:
  projection=json.loads((SC/(name+'-projection.json')).read_bytes());n=0
  for path,row in projection['inventory'].items():
   if not selected(path,projection['prefixes']):continue
   p=W/destination/path;raw=p.read_bytes();req(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],'recovery_selected_source_changed:'+path);n+=1
  req(n==projection['selected_files'],'recovery_projected_file_count')
  verified.append(dict(repository=name,commit=projection['commit'],verified_selected_files=n,unselected_policy_entries_not_materialized=True))
 totals=dict(tests=0,failures=0,errors=0,disabled=0,skipped=0);xmls=list((SO/'gtest').glob('*.xml'));req(len(xmls)==2,'recovery_test_xml_count')
 for p in xmls:
  root=ET.parse(p).getroot()
  for key in totals:totals[key]+=int(root.attrib.get(key,0))
  totals['skipped']+=len(root.findall('.//testcase/skipped'));files['original-results/gtest/'+p.name]=p
 req(totals==dict(tests=16,failures=0,errors=0,disabled=0,skipped=0),'recovery_actual16_tests_not_passed')
 for phase in ('configure','build','ctest'):
  result=json.loads((SO/(phase+'.json')).read_bytes());req(result['returncode']==0,'recovery_original_command_failed:'+phase)
  for stream in ('stdout','stderr'):req(file_record(Path(result[stream]['path']))==result[stream],'recovery_original_command_log_changed')
 dep=json.loads((SC/'dependency.json').read_bytes());actual={}
 for base,dirs,names in os.walk(Path(dep['root'])):
  dirs[:]=[d for d in dirs if d!='.git']
  for name in names:
   p=Path(base)/name;req(not p.is_symlink(),'recovery_dependency_symlink');raw=p.read_bytes();rel=p.relative_to(dep['root']).as_posix();actual[rel]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());files['dependency-GTest-source/'+rel]=p
 req(actual==dep['files'],'recovery_dependency_changed')
 proof=dict(kind='direct_component_tests_postcheck_recovery',schema_version=1,execution='completed',tests=totals,source_commits=sq['source_commits'],source_projections=verified,original_postcheck_failure=file_record(SO/'failure.json'),original_controller_closed=True,original_state=state,reason='All16 tests had passed. Finalizer erroneously required unselected policy entries from the full Git inventory. Recheck uses unchanged production selected(prefixes); no source/test/binary rerun.',new_CMake_calls=0,new_test_executions=0,new_Train=False,full_SDK_attested=False,dependency_Git_integrity_attested=False,exact_dependency_physical_source_retained=True,scientific_verdict=None)
 write('recovery-proof.json',proof)
 for p in SO.rglob('*'):
  if p.is_file():req(not p.is_symlink(),'recovery_original_artifact_symlink');files['original-results/'+p.relative_to(SO).as_posix()]=p
 for p in (SC.iterdir()):
  if p.is_file():files['original-controls/'+p.name]=p
 head=subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip();bundle=O/'original-controls.bundle'
 result=subprocess.run(['git','-C',str(SC),'bundle','create',str(bundle),'HEAD'],capture_output=True,timeout=60)
 req(result.returncode==0,'recovery_Git_bundle:'+result.stderr.decode(errors='replace'))
 files['Git-controls/original-controls.bundle']=bundle
 for p in prior.rglob('*'):
  if p.is_file():req(not p.is_symlink(),'recovery_prior_failure_symlink');files['prior-archive-failure/'+p.relative_to(prior).as_posix()]=p
 for n in ('recovery-proof.json',):files['recovery-results/'+n]=O/n
 for n in ('worker.py','request.json'):files['recovery-controls/'+n]=C/n
 body=create_native_bundle(files,O/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
 objects={n:store_data2(O/'primary'/n,DATA)for n in ('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=DATA)
 req(_source_snapshot(A,q['actor_commit'])==before,'recovery_actor_changed')
 req(shutil.disk_usage(B).free>=int(1.5*1024**3) and _allocated_output_bytes(O)<=16*1024**2,'recovery_output_bound')
 catalogue=dict(kind='timelearner_direct_component16_primary',schema_version=1,source_job=old,source_control_commit=head,proof=file_record(O/'recovery-proof.json'),tests=totals,objects=objects,members=len(body['members']),expanded_bytes=body['expanded_bytes'],exact_GTest_source_files=len(actual),exact_GTest_source_bytes=dep['source_bytes'],new_test_executions=0,new_Native_model_calls=0,scientific_verdict=None)
 write('catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',DATA);resolve(ref,data_root=DATA)
 write('terminal.json',dict(execution='completed',validity='actual16_direct_component_tests_and_full_source_primary',tests=totals,catalogue=ref,members=len(body['members']),expanded_bytes=body['expanded_bytes'],original_failure_preserved=True,source_and_dependency_unchanged=True,new_test_executions=0,new_Train=False,whole_stage9_complete=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if dl:disk.release(dl['token'],note='Exact original16 test recovery/source archive ended without rerunning tests.')
 if lease:pool.release(lease['token'],note='Only selected projection-source recheck, actual GTest XML and external primary publication.')
