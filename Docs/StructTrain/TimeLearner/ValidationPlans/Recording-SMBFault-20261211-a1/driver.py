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
volume=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3');vlease=None;target=Path(q['smb_output'])
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((actor,'read'),(Path(q['private_sdk']),'read'),(control,'read'),(out,'write'),(target,'write'))],
    ttl_seconds=1800,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=128*1024**2))
end=threading.Event();errors=[];accepted=False
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')
def budget():
    assert not errors,errors
    if target.exists():assert _allocated_output_bytes(target)<48*1024**2
    assert shutil.disk_usage(volume.disk_root).free>=32*1024**3
    assert _allocated_output_bytes(out)<112*1024**2 and shutil.disk_usage(base).free>=16*1024**3
def heartbeat():
    while not end.wait(3):
        try:
            registry.heartbeat(lease['token'],ttl_seconds=1800)
            if vlease is not None:volume.heartbeat(vlease['token'],ttl_seconds=1800)
            budget()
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
    out.mkdir();assert not target.exists();vlease=volume.reserve(q['job_id']+'-SMB',[dict(path=str(target),access='write')],ttl_seconds=1800,demands=dict(disk_bytes=64*1024**2));target.mkdir(parents=True);write('volume-reservation.json',vlease);(out/'cases').mkdir();(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
    write('reservation.json',lease);thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
    before=source_closure(actor);assert before['root']['head']==q['source_commit']
    sdk=Path(q['private_sdk']);os.environ['LD_LIBRARY_PATH']=str(sdk/'usr/lib/x86_64-linux-gnu')
    for key in ('CMAKE_PREFIX_PATH','CMAKE_TOOLCHAIN_FILE','VCPKG_ROOT'):os.environ.pop(key,None)
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    args=['/usr/bin/cmake','-S',str(control),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release',
      '-DRECORDING_SOURCE='+str(actor/'Rdk/Core/Utilities/Recording'),'-DCMAKE_C_COMPILER='+q['compiler_path'].replace('g++-11','gcc-11'),'-DCMAKE_EXPORT_COMPILE_COMMANDS=ON','-DCMAKE_MAKE_PROGRAM=/usr/bin/make',
      '-DCMAKE_CXX_COMPILER='+q['compiler_path'],'-DCMAKE_PREFIX_PATH='+str(sdk/'usr'),
      '-DCMAKE_CXX_STANDARD_INCLUDE_DIRECTORIES='+str(sdk/'usr/include')+';'+str(sdk/'usr/include/x86_64-linux-gnu')]
    assert run('configure',args)==0
    assert run('build',['/usr/bin/cmake','--build',str(build),'--target','scoped_smb_writer','scoped_fault','--parallel','1'])==0
    binary=build/'scoped_smb_writer';preload=build/'libscoped_fault.so';identity={n:file_record(p) for n,p in (('writer',binary),('shim',preload))};write('binaries.json',dict(identities=identity,resolved_libraries=resolved_libraries(binary)))
    import select,struct
    rows=[];baseline=None
    for mode in ('baseline','slow','short_eio','close'):
        phase=out/'cases'/mode;phase.mkdir();folder=target/mode;folder.mkdir();path=folder/'recording.nmrec'
        env=dict(os.environ);env.update(NMREC_FAULT_TARGET=str(path),NMREC_FAULT_ARM=str(phase/'armed'),NMREC_FAULT_LOG=str(phase/'operations.log'),NMREC_FAULT_MODE=mode)
        if mode!='baseline':env['LD_PRELOAD']=str(preload)
        args=[str(binary),str(path),mode];write(mode+'-command.json',dict(arguments=args,scoped_injection=mode!='baseline',target=str(path)))
        with (phase/'stderr').open('xb') as err:
            child=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,env=env,cwd=out)
            try:
                ready=select.select([child.stdout],[],[],30)[0];assert ready and child.stdout.readline()==b'READY\n','fault_fixture_not_ready'
                (phase/'armed').write_bytes(b'GO');stdout,_=child.communicate(b'GO\n',timeout=120)
            finally:
                if child.poll() is None:child.kill();child.wait(timeout=10)
        (phase/'stdout').write_bytes(stdout);assert child.returncode==0,(mode,child.returncode,(phase/'stderr').read_text())
        status=json.loads(stdout);ops=(phase/'operations.log').read_text() if (phase/'operations.log').exists() else ''
        if mode=='baseline':assert not ops;baseline=file_record(path)['sha256']
        elif mode=='slow':assert 'delayed_2ms' in ops and file_record(path)['sha256']==baseline
        elif mode=='short_eio':assert 'short_write_17bytes' in ops and 'injected_EIO' in ops
        else:assert 'injected_close_EIO_after_real_close' in ops
        with path.open('rb') as data:records=list(iter_trace_records(data,diagnostic=True))
        final=records[-1];closed=[r for r in records if r['kind']=='record' and r['type']==7]
        if mode in ('baseline','slow'):
            assert final['physical_complete'] and final['lifecycle_closed'] and final['samples']==20002 and final['observations']==2
        elif mode=='short_eio':
            assert status['invalid'] and not final['physical_complete'] and len(closed)==1 and closed[0]['value']['sample_count']==2
            with path.open('rb') as data:
                try:list(iter_trace_records(data))
                except ValueError:pass
                else:raise AssertionError('short_write_container_accepted')
        else:assert status['invalid'] and status['error']
        first=next(r for r in records if r['kind']=='sample_tile');assert struct.pack('<d',first['time'])==struct.pack('<d',-0.) and first['values']==struct.pack('<d',-0.)*17
        rows.append(dict(mode=mode,native_recording_status=status,reader_status=final,closed_observations=len(closed),container=file_record(path),operations=ops,process_closed=child.poll() is not None));budget()
    assert identity=={n:file_record(p) for n,p in (('writer',binary),('shim',preload))} and source_closure(actor)==before
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
    write('result.json',dict(execution='completed',cases=rows,actual_SMB_target=str(target),client_fault_injection_only=True,shared_network_not_disconnected=True,global_mounts_or_sessions_modified=False,no_neural_models_calculated=True,scientific_verdict=None,full_R1_R4_acceptance=False));accepted=True
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
    raise
finally:
    end.set()
    if 'thread' in globals():thread.join(timeout=10)
    if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',full_R1_R4_acceptance=False,scientific_verdict=None))
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    if set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}:
        if vlease is not None:volume.release(vlease['token'],note='Owned SMB fixture children closed; attempts retained')
        registry.release(lease['token'],note='Owned SMB fixture children closed; attempts retained')
