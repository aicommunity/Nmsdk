import os,sys,json,subprocess,shutil,threading,traceback,errno
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());actor=Path(q['source']);sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.trace_io import iter_trace_records
base=Path('/home/user/Nmsdk-experiments');sdk_build=actor.parent;out=base/'readbacks'/q['job_id'];build=out/'build'
assert not out.exists() and json.loads((sdk_build/'terminal.json').read_bytes())['full_sdk_built']
assert inspect(base/'controls'/sdk_build.name/'process')['all_processes_closed']
assert os.geteuid()!=0 and os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((actor,'read'),(Path(q['private_sdk']),'read'),(control,'read'),(out,'write'))],
    ttl_seconds=1800,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=512*1024**2))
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
def run(name,args,timeout=600):
    with (out/(name+'.stdout')).open('xb') as stdout,(out/(name+'.stderr')).open('xb') as stderr:
        child=subprocess.Popen(args,stdout=stdout,stderr=stderr,cwd=out)
        try:code=child.wait(timeout=timeout)
        finally:
            if child.poll() is None:child.kill();child.wait()
    write(name+'-result.json',dict(arguments=args,returncode=code));budget();return code
try:
    out.mkdir();(out/'cases').mkdir();(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
    write('reservation.json',lease);thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
    before=source_closure(actor);assert before['root']['head']==q['source_commit']
    sdk=Path(q['private_sdk']);os.environ['LD_LIBRARY_PATH']=str(sdk/'usr/lib/x86_64-linux-gnu')
    for key in ('CMAKE_PREFIX_PATH','CMAKE_TOOLCHAIN_FILE','VCPKG_ROOT'):os.environ.pop(key,None)
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    args=['/usr/bin/cmake','-S',str(actor/'Rdk/Tests/Recording'),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release',
      '-DRECORDING_QT_MAJOR=5','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON','-DCMAKE_MAKE_PROGRAM=/usr/bin/make',
      '-DCMAKE_CXX_COMPILER='+q['compiler_path'],'-DCMAKE_PREFIX_PATH='+str(sdk/'usr'),
      '-DCMAKE_CXX_STANDARD_INCLUDE_DIRECTORIES='+str(sdk/'usr/include')+';'+str(sdk/'usr/include/x86_64-linux-gnu')]
    assert run('configure',args)==0
    assert run('build',['/usr/bin/cmake','--build',str(build),'--target','recording_contract','recording_disk_full','--parallel','1'])==0
    binary=build/'recording_contract';binary_record=file_record(binary)
    binaries={name:dict(executable=file_record(build/name),resolved_libraries=resolved_libraries(build/name)) for name in ('recording_contract','recording_disk_full')}
    write('binaries.json',binaries)
    profiles=[]
    for count in (1,4,256):
        name='memory-'+str(count);path=out/'cases'/(name+'.nmrec')
        assert run(name,[str(binary),'memory',str(count),str(path)])==0
        value=json.loads((out/(name+'.stdout')).read_bytes())
        assert value['streams']==count and value['synthetic_fixture'] and value['peak_source']=='proc_self_status_VmHWM_current_exec_image'
        with path.open('rb') as data:
            for record in iter_trace_records(data):
                if record['kind']=='recording_status':status=record
        assert status['physical_complete'] and status['lifecycle_closed'] and status['samples']==value['samples']
        value['container']=file_record(path);profiles.append(value)
    denied=out/'cases/denied';denied.mkdir();denied.chmod(0o555)
    try:
        try:
            with (denied/'probe').open('xb'):pass
        except PermissionError as error:assert error.errno==errno.EACCES
        else:raise AssertionError('permission_fixture_not_effective')
        assert run('permission-denied',[str(binary),'session',str(denied/'trace.nmrec')])==1
        assert not (denied/'trace.nmrec').exists()
    finally:denied.chmod(0o755)
    faults=[]
    for kind in ('python','native'):
        phase=out/(kind+'-enospc');phase.mkdir();(phase/'tmpfs').mkdir()
        helper=control/(kind+'-enospc.py');shutil.copyfile(helper,phase/'namespace.py')
        request=dict(actor=str(actor),output=str(phase),native_binary=str(build/'recording_disk_full'),
            parent_mount_namespace=os.readlink('/proc/self/ns/mnt'),parent_user_namespace=os.readlink('/proc/self/ns/user'),
            parent_cgroup=Path('/proc/self/cgroup').read_text())
        (phase/'request.json').write_text(json.dumps(request))
        assert run(kind+'-enospc',['/usr/bin/unshare','--user','--map-root-user','--mount','--propagation','private',sys.executable,'-B',str(phase/'namespace.py')],timeout=120)==0
        assert not list((phase/'tmpfs').iterdir()) and not any(line.split()[4]==str(phase/'tmpfs') for line in Path('/proc/self/mountinfo').read_text().splitlines())
        value=json.loads((phase/'result.json').read_bytes());assert value['actual_os_errno']==28 and value['closed_observations_recovered']==1
        faults.append(value)
    assert source_closure(actor)==before and file_record(binary)==binary_record
    assert binaries=={name:dict(executable=file_record(build/name),resolved_libraries=resolved_libraries(build/name)) for name in binaries}
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
    budget();write('measurements.json',dict(profiles=profiles,faults=faults,
      all_RSS_deltas_within_8MiB_including_codec=all(v['peak_rss_delta_bytes']<=8*1024**2 for v in profiles),
      codec_allocator_readback_in_RSS=True,native_model_import_export_measured=False,SMB_disconnect_tested=False,
      full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
    raise
finally:
    end.set()
    if 'thread' in globals():thread.join(timeout=10)
    if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',full_R1_R4_acceptance=False,scientific_verdict=None))
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    if set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}:registry.release(lease['token'],note='Owned synchronous writer measurements and private namespace children closed')
