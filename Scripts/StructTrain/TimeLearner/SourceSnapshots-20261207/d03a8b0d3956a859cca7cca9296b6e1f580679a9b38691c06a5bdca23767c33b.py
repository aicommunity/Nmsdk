from pathlib import Path
import os, sys, json, hashlib, subprocess, traceback, time, shutil
sys.dont_write_bytecode = True
C = Path(__file__).resolve().parent
q = json.loads((C/'request.json').read_bytes())
B, A = Path(q['base']), Path(q['actor'])
O = B/'readbacks'/q['job_id']; assert not O.exists(); O.mkdir()
log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
sys.stdout = sys.stderr = log; sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
p = lease = None; started = time.monotonic()
def req(v,r):
    if not v: raise ValueError(r)
def write(n,v): return write_json_record(O/n,v,output_root=O)
def guard():
    req(time.monotonic()-started < 300 and not (C/'cancel.request').exists(),'CLI_wall_or_cancel')
    req(shutil.disk_usage(B).free >= int(1.5*1024**3) and _allocated_output_bytes(O) <= 8*1024**2,'CLI_disk_floor_or_bound')
    if lease: p.heartbeat(lease['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256'] == q['worker_sha256'],'CLI_worker_changed')
    before = _source_snapshot(A,q['actor_commit'])
    req(file_record(A/'Scripts/StructTrain/TimeLearner/__main__.py')['sha256'] == q['accepted_main_sha256'],'CLI_source_not_current_accepted_main')
    req(shutil.disk_usage(B).free >= int(1.5*1024**3)+8*1024**2,'CLI_disk_admission')
    p = Reservations.open_existing(B/'resource-reservations.sqlite3')
    lease = p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in ((A,'read'),(C,'read'),(O,'write'))],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
    write('reservation.json',lease)
    write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    cwd = O/'empty-cwd'; cwd.mkdir(); rows=[]
    env = {**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(A)}
    def execute(label,args,expected):
        guard()
        value = subprocess.run(['/usr/bin/python3','-B',*args],cwd=cwd,env=env,capture_output=True,timeout=25)
        (O/(label+'-stdout.txt')).write_bytes(value.stdout); (O/(label+'-stderr.txt')).write_bytes(value.stderr)
        req(value.returncode == expected,'CLI_unexpected_status:'+label)
        req(not list(cwd.iterdir()),'CLI_import_or_help_wrote_working_directory')
        rows.append(dict(id=label,arguments=args,returncode=value.returncode,stdout=file_record(O/(label+'-stdout.txt')),stderr=file_record(O/(label+'-stderr.txt')),model_calls=0))
    execute('import', ['-c','import Scripts.StructTrain.TimeLearner; import Scripts.StructTrain.TimeLearner.__main__'],0)
    execute('top-help',['-m','Scripts.StructTrain.TimeLearner','--help'],0)
    text=(O/'top-help-stdout.txt').read_text('utf8')
    for command in q['required_commands']:
        req(command in text,'CLI_required_route_absent:'+command)
        execute(command+'-help',['-m','Scripts.StructTrain.TimeLearner',command,'--help'],0)
    execute('unknown-command',['-m','Scripts.StructTrain.TimeLearner','nonexistent-timelearner-operation'],2)
    for command in ('train','export','evaluate','physical-model-evaluate'):
        execute(command+'-missing-input',['-m','Scripts.StructTrain.TimeLearner',command],2)
    req(_source_snapshot(A,q['actor_commit']) == before,'CLI_actor_changed'); guard()
    write('terminal.json',dict(kind='timelearner_current_CLI_route_acceptance',schema_version=1,execution='completed',accepted_root=q['accepted_root'],main_git_blob=q['main_git_blob'],main_sha256=q['accepted_main_sha256'],actor_commit=q['actor_commit'],required_commands=q['required_commands'],checks=rows,checks_count=len(rows),all_expected_statuses=True,import_and_help_empty_cwd_unchanged=True,source_namespace_unchanged=True,scientific_execution_retested=False,new_Native_calls=0,new_Train=False,whole_stage9_accepted=False,whole_plan_complete=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True)); raise
finally:
    if lease: p.release(lease['token'],note='Current CLI metadata/import/help and mandatory argument checks finished; no scientific execution.')
