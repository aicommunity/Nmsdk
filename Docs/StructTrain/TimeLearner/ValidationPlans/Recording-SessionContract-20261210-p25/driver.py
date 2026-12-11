import os,sys,json,time,shutil,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
base=Path(q['root']);source=base/'source';build=base/'build';out=base/'readback'
sys.path.insert(0,q['helper_source'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository,selected
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend_module
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
assert shutil.disk_usage(base.parent).free>=64*1024**3+2*1024**3
assert not base.exists();base.mkdir();out.mkdir()
(base/'tmp').mkdir();os.environ['TEMP']=str(base/'tmp');os.environ['TMP']=str(base/'tmp')
for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
for record in q['tools'].values():assert file_record(Path(record['path']))==record
for record in q['dependencies']:assert file_record(Path(record['path']))==record
for key in ('VCPKG_ROOT','BOOST_PATH','CMAKE_TOOLCHAIN_FILE'):os.environ.pop(key,None)
os.environ['PATH']=q['loader_path']+os.pathsep+os.environ['PATH'];os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ.pop('QT_PLUGIN_PATH',None)
os.environ['MSBUILDDISABLENODEREUSE']='1'
os.environ['VSCMD_SKIP_SENDTELEMETRY']='1'
roles=json.loads((control/'sources.json').read_bytes())
def write(name,value):
    with (out/name).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2)
def check_source():
    expected={}
    for role in roles:
        projection=role['projection'];prefix='' if role['relative']=='root' else role['relative']+'/'
        expected.update({prefix+n:v for n,v in projection['inventory'].items() if selected(n,projection['prefixes'])})
    names={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file() and '.git' not in p.relative_to(source).parts}
    assert names==set(expected),'source_namespace_changed'
    for name,value in expected.items():assert file_record(source/name)['sha256']==value['sha256']
last_guard=0.
last_members=0.;active_stage=None;member_keys=set()
import ctypes as C
api=backend_module._Windows()
open_job=C.WinDLL('kernel32',use_last_error=True).OpenJobObjectW
open_job.restype=api.W.HANDLE;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]
open_process=C.WinDLL('kernel32',use_last_error=True).OpenProcess
open_process.restype=api.W.HANDLE;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD]
def capture_members():
    global last_members
    if not active_stage or time.monotonic()-last_members<1:return
    last_members=time.monotonic();owned=out/active_stage/'owned-process.json'
    if not owned.exists():return
    info=json.loads(owned.read_bytes());job=open_job(4,False,info['job_name'])
    if not job:return
    try:
        for pid in api.pids(job):
            handle=open_process(0x1000,False,pid)
            if not handle:continue
            try:
                inside=api.W.BOOL();api.check(api.in_job(handle,job,C.byref(inside)))
                if not inside.value:continue
                identity=api.identity(handle);key=(pid,identity['creation_filetime'])
                if key in member_keys:continue
                member_keys.add(key)
                with (out/(active_stage+'-job-members.jsonl')).open('a',encoding='utf-8') as stream:
                    stream.write(json.dumps(dict(pid=pid,identity=identity,job_name=info['job_name']))+'\n')
            except OSError:pass
            finally:api.close(handle)
    finally:api.close(job)
def guard(_):
    capture_members()
    global last_guard
    now=time.monotonic()
    if now-last_guard<5:return
    last_guard=now
    # Conservative cluster-rounded extent plus metadata allowance per entry.
    used=0
    for root in (base,control):
        for directory,dirs,files in os.walk(root):
            used+=65536*(len(dirs)+len(files))
            for name in files:
                try:size=(Path(directory)/name).stat().st_size
                except FileNotFoundError:continue # a closed SQLite journal or compiler temporary
                used+=((size+65535)//65536)*65536
    assert used<2*1024**3,'snapshot_contract_disk_budget'
    assert shutil.disk_usage(base).free>=64*1024**3,'snapshot_contract_disk_floor'
accepted=False
try:
    write('build-environment.json',dict(MSBUILDDISABLENODEREUSE='1',scope='this driver and descendants only'))
    helper_before=_source_snapshot(Path(q['helper_source']),q['helper_commit'])
    restored={}
    for role in roles:
        destination=source if role['relative']=='root' else source/role['relative']
        restored[role['relative']]=restore_repository(destination,role['projection'],control)
    write('restore.json',restored);check_source();before=source_closure(source/'Rdk')
    guard(None);check_source()
    assert _source_snapshot(Path(q['helper_source']),q['helper_commit'])==helper_before
    accepted=True
finally:
    write('terminal.json',dict(execution='completed' if accepted else 'failed',testsRun=0,
        scope='Frozen source restoration only; tests execute in stock-consumer-a2',
        full_R1_R4_acceptance=False,scientific_verdict=None))
