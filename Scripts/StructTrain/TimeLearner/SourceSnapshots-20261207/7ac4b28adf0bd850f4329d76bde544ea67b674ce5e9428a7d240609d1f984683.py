from pathlib import Path
import sys,os,json,time,traceback,subprocess,hashlib,shutil
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.dont_write_bytecode=True;sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
assert C==B/'requests'/q['job_id'] and not O.exists() and not A.exists();O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],unit=q['unit']))
log=(O/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;started=time.monotonic()
try:
 while True:
  assert time.monotonic()-started<q['maximum_wait_seconds'] and not(C/'cancel.request').exists()
  if pool.inspect()['reserved']['slots']==0:
   assert shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes']
   try:
    lease=pool.reserve(q['job_id'],[dict(path=str(O),access='write'),dict(path=str(A),access='write'),dict(path=str(C),access='read'),dict(path=q['reused400_controls'],access='read'),dict(path=q['reused463_controls'],access='read'),dict(path=q['reused467_controls'],access='read'),dict(path=q['bootstrap_actor'],access='read')],demands=dict(slots=1,memory_bytes=1536*1024**2,disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200);break
   except ReservationError as e:
    if str(e)not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
  write(O/'progress.pending.json',dict(phase='waiting-for-existing-real-Main-lease',new_Native_calls=0));os.replace(O/'progress.pending.json',O/'progress.json');time.sleep(10)
 write(O/'reservation.json',lease);restored=restore_repository(A,load(C/'projection.json'),C);assert restored['commit']==q['actor_commit'];write(O/'source.json',restored);before=_source_snapshot(A,q['actor_commit'])
 decl=load(C/'declaration.json');fixtures=O/'fixtures';fixtures.mkdir()
 for name,description in decl['packets'].items():
  repo=fixtures/name;repo.mkdir();subprocess.run(['git','init','-q',str(repo)],check=True,capture_output=True)
  for packet in description['packets']:
   packet_path=C/packet['path'];assert packet_path.resolve().is_relative_to(C.resolve())or packet_path.resolve().is_relative_to(Path(q['reused400_controls']).resolve())or packet_path.resolve().is_relative_to(Path(q['reused463_controls']).resolve())or packet_path.resolve().is_relative_to(Path(q['reused467_controls']).resolve());raw=packet_path.read_bytes();assert len(raw)==packet['bytes'] and hashlib.sha256(raw).hexdigest()==packet['sha256'];subprocess.run(['git','-C',str(repo),'index-pack','--stdin'],input=raw,check=True,capture_output=True)
 root=fixtures/'root'
 for kind,name,key in [('tree','negative-root.tree','negative_tree_sha1'),('commit','negative-root.commit','negative_commit_sha1')]:
  oid=subprocess.check_output(['git','-C',str(root),'hash-object','-t',kind,'-w','--stdin'],input=(C/name).read_bytes()).decode().strip();assert oid==decl[key]
 py=dict(schema_version=2,source_closure=dict(kind='timelearner_Git_only_migration_CLI_acceptance',actor=q['actor_commit']),executable=file_record(Path(sys.executable)),app_ini=file_record(request),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={k:os.environ[k]for k in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']if k in os.environ},build_flags=dict(role='Python/Git source retrieval acceptance; no model executed'))
 py['runtime_identity']=runtime_content_identity(py);py['runtime_fingerprint']=digest_json(py['runtime_identity'])
 def guard(_):
  assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)+_allocated_output_bytes(A)<=q['maximum_output_bytes'];pool.heartbeat(lease['token'],ttl_seconds=1200)
 result=execute(py,['-B',str(C/'test_runner.py'),str(request),str(O)],A,O/'process',900,memory_bytes=512*1024**2,tasks=128,monitor=guard)
 assert result['execution']=='completed' and result['all_processes_closed'],result
 t=load(O/'tests.json');assert t['testsRun']==1 and t['expected_tests']==1 and t['skipped']==t['failures']==t['errors']==0
 P=O/'cli'/('migration-cli-'+str(q['expected_source_records']));positive=load(P/'positive.json');negative=load(P/'restored-path-negative.json');proof=load(P/'result.json');assert positive['source_records_verified']==len(positive['checks'])==q['expected_source_records'] and not positive['whole_migration_attested'] and not positive['runtime_equivalence_attested'];assert proof['git_metadata_unchanged'] and not proof['archived_scripts_materialized_or_executed'];assert negative['reason']=='migration_old_path_still_present:'+decl['last_retired_path'];assert _source_snapshot(A,q['actor_commit'])==before
 for description in decl['packets'].values():
  for packet in description['packets']:
   raw=(C/packet['path']).read_bytes();assert len(raw)==packet['bytes'] and hashlib.sha256(raw).hexdigest()==packet['sha256'],'source_packet_changed_after_test'
 write(O/'terminal.json',dict(execution='completed',source_records_verified=q['expected_source_records'],retired_records=decl['expected_retired_records'],moved_records=decl['expected_moved_records'],tests=file_record(O/'tests.json'),positive=file_record(P/'positive.json'),negative=file_record(P/'restored-path-negative.json'),proof=file_record(P/'result.json'),process_result=file_record(O/'process/result.json'),source_root=decl['target_root'],git_metadata_unchanged=True,archived_scripts_materialized_or_executed=False,source_record_set_sha256=decl['source_record_set_sha256'],whole_migration_attested=False,new_model_execution=False,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
finally:
 if lease is not None and (not(O/'process/contained/request.json').exists() or inspect(O/'process/contained')['all_processes_closed']):pool.release(lease['token'],note='Git-only production CLI acceptance ended; no historical script or Native executed')
