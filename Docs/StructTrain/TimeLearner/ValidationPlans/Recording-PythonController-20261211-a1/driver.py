import os,sys,json,shutil,threading,subprocess,traceback
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());actor=Path(q['actor']);sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository,selected
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
base=Path('/home/user/Nmsdk-experiments');out=base/'readbacks'/q['job_id'];assert not out.exists()
assert os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((actor,'read'),(control,'read'),(out,'write'))],
    ttl_seconds=1800,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=512*1024**2))
end=threading.Event();errors=[];accepted=False
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')
def budget():
    assert not errors,errors
    assert _allocated_output_bytes(out)<448*1024**2 and shutil.disk_usage(base).free>=16*1024**3
def heartbeat():
    while not end.wait(3):
        try:registry.heartbeat(lease['token'],ttl_seconds=1800);budget()
        except BaseException as error:
            errors.append(str(error));unit=Path(Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]).name
            assert unit.startswith('timelearner-') and unit.endswith('.service')
            subprocess.run(['/usr/bin/systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit],check=True,timeout=15);return
try:
    out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
    before=_source_snapshot(actor,q['actor_commit']);roles=json.loads((control/'sources.json').read_bytes());source=out/'source'
    for role in roles:
        restore_repository(source if role['relative']=='root' else source/role['relative'],role['projection'],control)
    expected={}
    for role in roles:
        projection=role['projection'];prefix='' if role['relative']=='root' else role['relative']+'/'
        expected.update({prefix+n:v for n,v in projection['inventory'].items() if selected(n,projection['prefixes'])})
    actual={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file() and '.git' not in p.relative_to(source).parts}
    assert actual==set(expected)
    for name,value in expected.items():assert file_record(source/name)['sha256']==value['sha256']
    closure=source_closure(source);assert closure['root']['head']==q['source_commit'];write('source-closure.json',closure)
    assert _source_snapshot(actor,q['actor_commit'])==before
    for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
    budget();write('restored.json',dict(source=str(source),commit=q['source_commit'],files=len(expected),
      roles=[dict(relative=r['relative'],commit=r['projection']['commit']) for r in roles],native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
    raise
finally:
    end.set()
    if 'thread' in globals():thread.join(timeout=10)
    if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None))
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    if set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}:registry.release(lease['token'],note='Owned synchronous source restoration children closed')
