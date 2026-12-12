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
assert shutil.disk_usage(base).free>=16*1024**3+512*1024**2
r=Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=r.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((actor,'read'),(control,'read'),(Path(q['private_sdk']).parent,'read'),(out,'write'))],ttl_seconds=3600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=512*1024**2))
stop=threading.Event();errors=[]
unit=Path(Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]).name
assert unit.startswith('timelearner-') and unit.endswith('.service')
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2)
def guard():
    while not stop.wait(3):
        try:
            r.heartbeat(lease['token'],ttl_seconds=3600)
            assert _allocated_output_bytes(out)<448*1024**2
            assert shutil.disk_usage(base).free>=16*1024**3
        except BaseException as error:
            errors.append(str(error))
            try:write('resource-limit.json',dict(reason=str(error),only_owned_group_stopped=True))
            finally:subprocess.run(['/usr/bin/systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit],check=True,timeout=15)
            return
def run(name,args,timeout=1200):
    with (out/(name+'-stdout.log')).open('xb') as stdout,(out/(name+'-stderr.log')).open('xb') as stderr:
        child=subprocess.Popen(args,stdout=stdout,stderr=stderr,cwd=out)
        try:assert child.wait(timeout=timeout)==0,name+' failed'
        finally:
            if child.poll() is None:child.kill();child.wait()
    assert not errors,errors
try:
    out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start()
    before=_source_snapshot(actor,q['actor_commit'])
    sdk=Path(q['private_sdk']);sdk_expected=json.loads((control/'sdk-files.json').read_bytes())
    def check_sdk():
        actual={}
        for directory,dirs,files in os.walk(sdk,followlinks=False):
            for name in dirs+files:
                path=Path(directory)/name
                if path.is_symlink():actual[path.relative_to(sdk).as_posix()]=dict(symlink=os.readlink(path))
                elif path.is_file():actual[path.relative_to(sdk).as_posix()]=file_record(path)
        assert actual==sdk_expected,'private SDK changed'
    check_sdk()
    os.environ['LD_LIBRARY_PATH']=str(sdk/'usr/lib/x86_64-linux-gnu')
    for key in ('CMAKE_PREFIX_PATH','CMAKE_TOOLCHAIN_FILE','VCPKG_ROOT'):os.environ.pop(key,None)

    roles=json.loads((control/'sources.json').read_bytes());source=out/'source'
    for role in roles:
        target=source if role['relative']=='root' else source/role['relative']
        restore_repository(target,role['projection'],control)
    def check_source():
        expected={}
        for role in roles:
            projection=role['projection'];prefix='' if role['relative']=='root' else role['relative']+'/'
            expected.update({prefix+n:v for n,v in projection['inventory'].items() if selected(n,projection['prefixes'])})
        actual={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file() and '.git' not in p.relative_to(source).parts}
        assert actual==set(expected),'source namespace changed'
        for n,v in expected.items():assert file_record(source/n)['sha256']==v['sha256']
    check_source()
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    build=out/'build';(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp')
    run('configure',['/usr/bin/cmake','-S',str(source/'Rdk/Tests/Recording'),'-B',str(build),'-DRECORDING_CONSOLE_SOURCE='+str(source),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_PROJECT_INCLUDE_BEFORE='+str(control/'glog-unwind.cmake'),'-DCMAKE_CXX_COMPILER='+q['compiler_path'],'-DCMAKE_PREFIX_PATH='+str(sdk/'usr'),'-DRECORDING_EXTRA_INCLUDE='+str(sdk/'usr/include')+';'+str(sdk/'usr/include/x86_64-linux-gnu'),'-DCMAKE_MAKE_PROGRAM=/usr/bin/make'])
    relocation=(build/'glog-relocation.txt').read_text()
    assert '/usr/lib/x86_64-linux-gnu/libunwind.so.8.0.1' in relocation and '/usr/lib/x86_64-linux-gnu/libunwind.so;' not in relocation
    run('build-contracts',['/usr/bin/cmake','--build',str(build),'--target','recording_contract','recording_model_store','recording_recognition_reader','recording_compact_matrix','--parallel','1'])
    run('ctest',['/usr/bin/ctest','--test-dir',str(build),'--output-on-failure','--output-junit',str(out/'ctest.xml')])
    binary=build/'recording_recognition_reader';write('binary.json',dict(executable=file_record(binary),resolved_libraries=resolved_libraries(binary),loaded_process_files=None,scope='recording reader contract and console syntax; not NeuroModeler SDK'))
    check_source();write('contract-checkpoint.json',dict(execution='completed',ctest=file_record(out/'ctest.xml')))
    run('syntax',['/usr/bin/cmake','--build',str(build),'--target','recording_console_syntax','--parallel','1'])
    validation_arguments=['--output',str(out/'technical-validation.json'),'--ctest-junit',str(out/'ctest.xml'),
        '--cpp-profile','portable13','--contract-build',str(build),'--cpp-source-root',str(source)]
    validation_code='import sys;sys.path.insert(0,'+repr(str(source))+');from Scripts.StructTrain.TimeLearner.recording_validation import main;raise SystemExit(main('+repr(validation_arguments)+'))'
    compile(validation_code,'frozen-technical-validation','exec')
    run('technical-validation',[sys.executable,'-I','-B','-c',validation_code])
    technical=json.loads((out/'technical-validation.json').read_bytes())
    assert technical['passed'] and technical['cpp']['testsRun']==13 and technical['python']['testsRun']==132 and not technical['python']['skipped']
    check_source();check_sdk();assert _source_snapshot(actor,q['actor_commit'])==before
    for path,sha in q['tools'].items():assert file_record(Path(path))['sha256']==sha
    for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
    write('terminal.json',dict(execution='completed',reader_contract=True,console_syntax=True,syntax_units=14,python_tests=132,cpp_tests=13,scientific_verdict=None,full_R1_R4_acceptance=False))
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
    raise
finally:
    stop.set()
    if 'thread' in globals():thread.join(timeout=10)
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    if set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}:r.release(lease['token'],note='Owned synchronous contract build and private mount namespace closed')
