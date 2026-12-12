import os,sys,json,subprocess,shutil,threading,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
actor=Path(q['actor']);sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository,selected
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
base=actor.parent.parent;out=base/'readbacks'/q['job_id'];assert not out.exists()
for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
assert os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
assert shutil.disk_usage(base).free>=16*1024**3+256*1024**2
r=Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=r.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((actor,'read'),(control,'read'),(out,'write'))],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=256*1024**2))
stop=threading.Event();errors=[]
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2)
def guard():
    while not stop.wait(3):
        try:
            r.heartbeat(lease['token'],ttl_seconds=1200)
            assert _allocated_output_bytes(out)<224*1024**2
            assert shutil.disk_usage(base).free>=16*1024**3
        except BaseException as error:
            errors.append(str(error))
            import signal
            group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
            for pid in map(int,(group/'cgroup.procs').read_text().split()):
                if pid!=os.getpid():
                    try:os.kill(pid,signal.SIGTERM)
                    except ProcessLookupError:pass
            return
def run(name,args,timeout=600):
    with (out/(name+'-stdout.log')).open('xb') as stdout,(out/(name+'-stderr.log')).open('xb') as stderr:
        child=subprocess.Popen(args,stdout=stdout,stderr=stderr)
        try:assert child.wait(timeout=timeout)==0,name+' failed'
        finally:
            if child.poll() is None:child.kill();child.wait()
    assert not errors,errors
try:
    out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start()
    before=_source_snapshot(actor,q['actor_commit'])
    projection=json.loads((control/'rdk.json').read_bytes());source=out/'source'
    write('restore.json',restore_repository(source,projection,control))
    def check_source():
        expected={n:v for n,v in projection['inventory'].items() if selected(n,projection['prefixes'])}
        actual={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file() and '.git' not in p.relative_to(source).parts}
        assert actual==set(expected),'source namespace changed'
        for n,v in expected.items():assert file_record(source/n)['sha256']==v['sha256']
    check_source()
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    build=out/'build'
    run('configure',['/usr/bin/cmake','-S',str(source/'Tests/Recording'),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_COMPILER=/usr/bin/g++','-DCMAKE_MAKE_PROGRAM=/usr/bin/make'])
    run('build',['/usr/bin/cmake','--build',str(build),'--target','recording_model_store','--parallel','1'])
    run('ctest',['/usr/bin/ctest','--test-dir',str(build),'-R','^recording_model_store$','--output-on-failure','--output-junit',str(out/'ctest.xml')])
    binary=build/'recording_model_store';write('binary.json',dict(executable=file_record(binary),resolved_libraries=resolved_libraries(binary),loaded_process_files=None,scope='snapshot-only input, disk index, streamed members and model object store contract; not full SDK'))
    check_source();assert _source_snapshot(actor,q['actor_commit'])==before
    for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
    write('terminal.json',dict(execution='completed',snapshot_object_contract=True,scientific_verdict=None,full_R1_R4_acceptance=False))
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
    raise
finally:
    stop.set()
    if 'thread' in globals():thread.join(timeout=10)
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    if set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}:r.release(lease['token'],note='Owned synchronous contract build and private mount namespace closed')
