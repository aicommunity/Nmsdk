import sys,os,json,hashlib,subprocess,threading,shutil,traceback,errno
from pathlib import Path
actor=Path('/media/user/Data/TimeLearnerRefactor/operators/recording-a350824e-20261207-a2');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository,selected
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.trace_io import FrameReader,iter_trace_records
control=Path(__file__).resolve().parent;q=load(control/'request.json');base=Path(q['base'])
require(control==base/'controls'/q['job_id'] and file_record(Path(__file__))['sha256']==q['driver_sha256'],'memory_driver_binding')
out=base/'readbacks'/q['job_id'];source=base/('source-'+q['job_id']);build=base/('build-'+q['job_id'])
require(not any(p.exists() for p in (out,source,build)),'memory_output_exists')
os.nice(10);os.sched_setaffinity(0,{max(os.sched_getaffinity(0))});require(os.geteuid()!=0,'memory_permission_fixture_requires_unprivileged_user')
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(control),access='read'),dict(path=str(actor),access='read'),
    *[dict(path=str(p),access='write') for p in (source,build,out)]],ttl_seconds=1800,
    demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=256*1024**2))
end=threading.Event();errors=[];thread=None
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def guard():
    registry.heartbeat(lease['token'],ttl_seconds=1800)
    require(shutil.disk_usage(base).free>=16*1024**3,'memory_disk_floor')
    require(sum(_allocated_output_bytes(p) for p in (source,build,out) if p.exists())<=192*1024**2,'memory_output_budget')
def watch():
    while not end.wait(5):
        try:guard()
        except BaseException as error:
            errors.append(str(error));unit=Path(Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]).name
            subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit],check=True);return
def command(name,args,**options):
    with (out/(name+'.stdout')).open('xb') as stdout,(out/(name+'.stderr')).open('xb') as stderr:
        result=subprocess.run(args,stdout=stdout,stderr=stderr,timeout=600,**options)
    write(name+'-result.json',dict(arguments=args,returncode=result.returncode));guard();return result.returncode
def snapshot(projection):
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
    require(subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],env=env).decode().strip()==projection['commit'],'memory_source_head')
    require(not subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=all','--ignore-submodules=all'],env=env).strip(),'memory_source_dirty')
    expected={n:dict(bytes=r['bytes'],sha256=r['sha256']) for n,r in projection['inventory'].items() if selected(n,projection['prefixes'])}
    actual={}
    for path in source.rglob('*'):
        if '.git' in path.relative_to(source).parts:continue
        require(not path.is_symlink(),'memory_source_alias')
        if path.is_file():
            r=file_record(path);actual[path.relative_to(source).as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
    require(actual==expected and len(actual)==projection['selected_files'],'memory_source_namespace')
    return actual
try:
    out.mkdir();(out/'cases').mkdir();(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
    write('reservation.json',lease);guard();thread=threading.Thread(target=watch,daemon=True);thread.start()
    before_actor=_source_snapshot(actor,q['actor_commit'])
    require(file_record(control/'source.json')['sha256']==q['source_sha256'],'memory_source_declaration_changed')
    projection=load(control/'source.json');write('restore.json',restore_repository(source,projection,control));before=snapshot(projection)
    for role,record in q['tools'].items():require(file_record(Path(record['path']))==record,'memory_tool_changed:'+role)
    cmake=q['tools']['cmake']['path'];build.mkdir()
    require(command('configure',[cmake,'-S',str(source/'Tests/Recording'),'-B',str(build),'-G','Unix Makefiles',
        '-DCMAKE_BUILD_TYPE=Release','-DRECORDING_QT_MAJOR=6','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
        '-DCMAKE_MAKE_PROGRAM='+q['tools']['build_tool']['path'],'-DCMAKE_CXX_COMPILER='+q['tools']['compiler']['path']])==0,'memory_configure_failed')
    require(command('build',[cmake,'--build',str(build),'--target','recording_contract','--parallel','1'])==0,'memory_build_failed')
    binary=build/'recording_contract';binary_record=file_record(binary)
    write('binary.json',dict(executable=binary_record,resolved_libraries=resolved_libraries(binary),
        loaded_process_files=None,loaded_process_provenance='not captured for auxiliary codec fixture',full_SDK=False))
    results=[]
    for count in (1,4,256):
        name='memory-'+str(count);path=out/'cases'/(name+'.nmrec')
        require(command(name,[str(binary),'memory',str(count),str(path)])==0,'memory_profile_failed')
        value=load(out/(name+'.stdout'));require(value['streams']==count and value['synthetic_fixture'] is True and value['peak_source']=='proc_self_status_VmHWM_current_exec_image','memory_profile_identity')
        status=None
        with path.open('rb') as data:
            for record in iter_trace_records(data):
                if record['kind']=='recording_status':status=record
        require(status['physical_complete'] and status['lifecycle_closed'] and status['samples']==value['samples'],'memory_profile_readback')
        value['container']=file_record(path);results.append(value)
    denied=out/'cases/denied';denied.mkdir();denied.chmod(0o555)
    try:
        try:
            with (denied/'probe').open('xb'):pass
        except PermissionError as error:require(error.errno==errno.EACCES,'permission_fixture_errno')
        else:raise RuntimeError('permission_fixture_not_effective')
        require(command('permission-denied',[str(binary),'session',str(denied/'trace.nmrec')])==1 and
                not (denied/'trace.nmrec').exists(),'permission_denied_did_not_reject_writer')
    finally:denied.chmod(0o755)
    helper=control/'file-limit.py';require(file_record(helper)['sha256']==q['file_limit_sha256'],'memory_file_limit_helper_changed')
    partial=out/'cases/file-limit.nmrec'
    require(command('file-limit',[sys.executable,'-B',str(helper),str(binary),str(partial)])==1,'file_limit_did_not_reject_writer')
    require(partial.is_file() and 0<partial.stat().st_size<=4096,'file_limit_fixture_bytes')
    with partial.open('rb') as data:
        reader=FrameReader(data,diagnostic=True);sum(1 for _ in reader)
    require(not reader.complete and reader.error is not None,'file_limit_prefix_claimed_complete')
    guard();require(not errors and snapshot(projection)==before and _source_snapshot(actor,q['actor_commit'])==before_actor,'memory_source_changed')
    require(file_record(binary)==binary_record and file_record(Path(__file__))['sha256']==q['driver_sha256'],'memory_driver_or_binary_changed')
    write('terminal.json',dict(kind='nmrec_writer_memory_and_io_measurement',schema_version=1,execution='completed',
        profiles=results,profile_count=3,unprivileged_permission_denied_rejected=True,file_size_exhaustion_rejected=True,
        actual_ENOSPC_tested=False,SMB_disconnect_tested=False,
        all_RSS_deltas_within_8MiB_including_codec=all(v['peak_rss_delta_bytes']<=8*1024**2 for v in results),
        codec_and_allocator_in_RSS=True,native_model_import_export_measured=False,monitor_errors=errors,scientific_verdict=None))
except BaseException as error:
    write('failure.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
    end.set()
    if thread is not None:thread.join(timeout=15)
    own=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    if set(map(int,(Path('/sys/fs/cgroup')/own.lstrip('/')/'cgroup.procs').read_text().split()))=={os.getpid()}:
        registry.release(lease['token'],note='Owned writer measurement and all synchronous compiler/fixture children closed')
