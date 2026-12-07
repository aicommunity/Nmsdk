from pathlib import Path
import os,sys,json,base64,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
job='Elder-inhibition-ClassicNs-Both-complete-recognition-primary-20261203-r2';D=T/(job+'-controls');D.mkdir()
origin=r'''from pathlib import Path
import sys,json,subprocess,base64,hashlib,datetime
sys.dont_write_bytecode=True;A=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
B=Path('/media/user/Data/TimeLearnerRefactor');j='m40-inhibition-classicns-both-recognition-20261203-r3';O=B/'readbacks'/j;term=json.loads((O/'terminal.json').read_bytes());assert term['execution']=='completed'and term['all_owned_Native_groups_closed'];state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j,'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
roots={'recognition':O,'conversion':B/'readbacks'/(j+'-conversion'),'conversion-inputs':B/'readbacks'/(j+'-conversion-inputs'),'preserved-refusal-r1':B/'readbacks'/'m40-inhibition-classicns-both-recognition-20261203-r1','preserved-refusal-r2':B/'readbacks'/'m40-inhibition-classicns-both-recognition-20261203-r2'};out={};units=[]
for label,R in roots.items():
 assert R.is_dir();snap=snapshot(R.parent,[R.name]);out[label]=dict(origin=str(R),receiver='/mnt/disk4tb/TimeLearnerRefactor/readbacks/'+R.name,files={n:dict(bytes=v['bytes'],sha256=v['sha256'])for n,v in snap['regular'][R.name].items()},links=snap['links'][R.name])
 for p in R.rglob('owned-unit.json'):
  v=inspect(p.parent);assert v['all_processes_closed'];units.append(dict(directory=str(p.parent),binding=v['binding'],observation=v))
P=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/requests/M40-ClassicNs-Both-recognition-primary-Git-inputs-20261203-r1');assert not P.exists();P.mkdir();(P/'.gitattributes').write_bytes(b'* -text\n');gitrefs={}
for n in [j,j+'-conversion','m40-inhibition-classicns-both-recognition-20261203-r1','m40-inhibition-classicns-both-recognition-20261203-r2']:
 C=B/'requests'/n;head=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip();dest=P/(n+'-controls.bundle');subprocess.run(['git','-C',str(C),'bundle','create',str(dest),'HEAD'],check=True,capture_output=True,timeout=120);subprocess.run(['git','-C',str(C),'bundle','verify',str(dest)],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()==head;gitrefs[n]=dict(commit=head,bundle=file_record(dest))
runtime=Path(json.loads((B/'requests'/j/'request.json').read_bytes())['runtime']);(P/'source-console-runtime.json').write_bytes(runtime.read_bytes())
proof=dict(kind='timelearner_closed_Linux_recognition_origin_snapshot',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),original_host='M40',original_unit=state,roots=out,closed_units=units,actual_terminal=term,terminal_record=file_record(O/'terminal.json'),Git_controls=gitrefs,source_runtime=file_record(runtime),new_Native_calls=0);(P/'origin-proof.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
def git(*a,raw=None):return subprocess.check_output(['git','-C',str(P),*a],input=raw,stderr=subprocess.STDOUT)
git('init','-q');git('add','.');git('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Freeze closed Classic Ns Both recognition inventory and actual controls');head=git('rev-parse','HEAD').decode().strip();pack=git('pack-objects','--revs','--stdout',raw=(head+'\n').encode());print(json.dumps(dict(commit=head,pack_sha256=hashlib.sha256(pack).hexdigest(),pack=base64.b64encode(pack).decode())))
'''
transport=remote('Elder-ClassicNs-Both-recognition-origin-Git','17',origin,timeout=55);pack=base64.b64decode(transport['pack'],validate=True);assert hashlib.sha256(pack).hexdigest()==transport['pack_sha256'];(D/'source-controls.pack').write_bytes(pack)
source=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner/FirstInhibitionClassicNsFullPrimary-20261203.json');old=json.loads(source.read_bytes())
worker=r'''from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,time,traceback,stat,threading
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,DATA,AR=map(Path,[q[k]for k in('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];W=DATA/'workspaces/closed-recognition-publication'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);log=(O/'collector.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
p=d=l=dl=None;started=time.monotonic();done=threading.Event();errors=[];thread=None
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def git(*a,raw=None):return subprocess.check_output(['git','-C',str(W/'input-controls'),*a],input=raw,stderr=subprocess.STDOUT)
def guard():
 req(not errors and time.monotonic()-started<7200 and not(C/'cancel.request').exists(),'closed_recognition_collect_cancel_or_wall');req(shutil.disk_usage(B).free>=1536*1024**2 and _allocated_output_bytes(O)<=32*1024**2,'closed_recognition_metadata_floor_or_bound');req(shutil.disk_usage(DATA).free>=32*1024**3 and _allocated_output_bytes(W)<=512*1024**2,'closed_recognition_shared_floor_or_bound')
 if l:p.heartbeat(l['token'],ttl_seconds=1200)
 if dl:d.heartbeat(dl['token'],ttl_seconds=1200)
def watch():
 while not done.wait(10):
  try:guard()
  except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'closed_recognition_collector_changed');_data_root(DATA);before=_source_snapshot(A,q['actor_commit']);req(shutil.disk_usage(B).free>=1536*1024**2+32*1024**2,'closed_recognition_metadata_admission');req(shutil.disk_usage(AR).free>=8*1024**3+1024**2,'closed_recognition_small_archive_index_admission')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(AR,'read'),(Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks'),'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2));dl=d.reserve(q['job_id'],[dict(path=str(W),access='write'),dict(path=str(DATA/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**3));write('reservations.json',dict(main=l,shared=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 (W/'input-controls').mkdir();git('init','-q');raw=(C/'source-controls.pack').read_bytes();req(hashlib.sha256(raw).hexdigest()==q['source_pack_sha256'],'closed_recognition_input_Git_packet_changed');git('index-pack','--stdin',raw=raw);git('checkout','-qb','codex/declared-source-controls',q['source_control_commit']);proof=json.loads((W/'input-controls/origin-proof.json').read_bytes());req(proof['original_host']=='M40'and'MainPID=0\n'in proof['original_unit']and proof['actual_terminal']['execution']=='completed'and proof['actual_terminal']['all_owned_Native_groups_closed'],'closed_recognition_origin_not_closed')
 files={};readbacks=[]
 for label,row in proof['roots'].items():
  R=Path(row['receiver']);req(R==Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks')/Path(row['origin']).name,'closed_recognition_source_alias_mapping');declarations=[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in row['files'].items()];verify_closed_namespace(R,declarations,row['links']);readbacks.append(dict(label=label,receiver=str(R),origin=row['origin'],regular_files=len(row['files']),links=len(row['links'])))
  for n in row['files']:files[label+'/'+n]=R/n
  for n,link in row['links'].items():
   path=R/n;target=path.resolve(strict=True);req(path.name in ALIASES and target.is_relative_to(R)and target.is_file(),'closed_recognition_unsupported_link');files[label+'/'+n]=target
  guard()
 for path in (W/'input-controls').iterdir():
  if path.is_file():files['controls/'+path.name]=path
 for n in ['worker.py','request.json']:files['producer/'+n]=C/n
 req(sum(p.stat().st_size for p in files.values())<=256*1024**2,'closed_recognition_total_source_bound');write('origin-readback.json',dict(roots=readbacks,original_groups_not_reinspected_on_this_other_host=True,origin_group_proof='controls/origin-proof.json'))
 sourcecat=resolve(q['source_Train_primary'],AR,data_root=DATA);original=json.loads(sourcecat.read_bytes());req(original['members']==654 and original['training_outcome']=='invalid_observation'and not original['completed_boundary'],'closed_recognition_original_Train_archive_changed')
 for ref in original['objects'].values():resolve(ref,AR,data_root=DATA)
 bundle=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);guard();objects={n:store_data2(W/'primary'/n,DATA)for n in ['bundle.json','primary.tar.xz']}
 for ref in objects.values():resolve(ref,AR,data_root=DATA)
 for label,row in proof['roots'].items():
  R=Path(row['receiver']);verify_closed_namespace(R,[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in row['files'].items()],row['links']);guard()
 catalogue=dict(kind='timelearner_closed_linux_recognition_composite_primary',schema_version=1,parts=dict(source_Train=dict(catalogue=q['source_Train_primary'],members=654,objects=original['objects']),recognition=dict(objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'])),source_cases=[dict(case_id='Classic-Ns-Gen-both',source_training_outcome='invalid_observation',completed_boundary=False,recognition=proof['actual_terminal'],recognition_member_prefix='recognition',baseline_directory='baseline/native',Test_directory='frozen-test/native')],original_source_controller_failure_preserved=True,actual_recognition_observations=16,source_runtime_auxiliary_role_unknowns_not_upgraded=True,source_files_deleted=False,new_Native_calls=0,independent_reader_complete=False,scientific_verdict=None)
 write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);named=AR/'experiments/2026-12-03/M40-ClassicNs-Both-complete-recognition-primary-20261203.json';named.parent.mkdir(parents=True,exist_ok=True);data=(O/'catalogue.json').read_bytes()
 with named.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
 req(named.read_bytes()==data,'closed_recognition_named_catalogue_changed');req(_source_snapshot(A,q['actor_commit'])==before,'closed_recognition_archive_actor_changed');guard();write('terminal.json',dict(execution='completed',validity='valid_closed_composite_primary',catalogue=ref,named_catalogue=file_record(named),parts=catalogue['parts'],members_new=len(bundle['members']),source_Train_members_reused=654,actual_recognition_observations=16,new_Native_calls=0,independent_reader_complete=False,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,no_automatic_retry=True,source_files_deleted=False));raise
finally:
 done.set()
 if thread:thread.join(timeout=15)
 if dl:d.release(dl['token'],note='Closed recognition composite publication ended; original sources retained')
 if l:p.release(l['token'],note='Closed recognition publication ended; no Native calls')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());q=dict(kind='timelearner_closed_linux_recognition_composite_archive',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/timelearner-refactor',actor='/home/user/timelearner-refactor/operators/inhibition-science-a95ea782c641-20261203',actor_commit='a95ea782c641c5f39c886106b803f2b7fa33124d',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',source_control_commit=transport['commit'],source_pack_sha256=transport['pack_sha256'],source_Train_primary=old['external_archive']['catalogue'],worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),new_Native_calls=0,source_files_deleted=False)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('11',q['base'],job,D,memory=2*1024**3,wall=7800);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
