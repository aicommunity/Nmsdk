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
                except FileNotFoundError:continue # a closed journal or compiler temporary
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
    backend=file_record(Path(backend_module.__file__))
    commands=[('configure',q['tools']['cmake'],['-S',str(source/'Rdk/Tests/Recording'),'-B',str(build),'-G','Visual Studio 17 2022','-A','x64',
        '-DCMAKE_PREFIX_PATH='+q['qt_prefix'],'-DZLIB_INCLUDE_DIR='+q['zlib_include'],'-DZLIB_LIBRARY_RELEASE='+q['zlib_library'],
        '-DCMAKE_TOOLCHAIN_FILE=','-DCMAKE_AUTOGEN_PARALLEL=1','-DRECORDING_CONSOLE_SOURCE='+source.as_posix()]),
        ('build',q['tools']['cmake'],['--build',str(build),'--config','Release','--target','recording_contract','recording_model_store','recording_recognition_reader','--parallel','1']),
        ('test',q['tools']['ctest'],['--test-dir',str(build),'-C','Release','--output-on-failure','--output-junit',str(out/'ctest.xml')])]
    commands += [('fixture',None,['session-proofs',str(out/'fixture-output')]),
        ('interop',q['tools']['python'],['-I','-B',str(control/'run_interop.py'),str(source),str(out/'fixture/stdout.log'),str(out/'fixture-output'),str(out/'cross-language.json')])]
    for stage,tool,args in commands:
        if tool is None:tool=file_record(build/'Release/recording_recognition_reader.exe')
        active_stage=stage
        check_source();guard(None)
        manifest=dict(schema_version=2,windows_source_root=str(source/'Rdk'),source_closure=before,
            executable=tool,app_ini=file_record(control/'request.json'),compiler=q['tools']['compiler'],
            resolved_libraries=q['dependencies']+[tool],loaded_process_files=None,windows_backend=backend,
            build_flags=dict(role='recording_session_contract_'+stage,source_projection_sha256=q['controls']['sources.json'],source_scope='selected contracts only; whole role namespace checked by driver',parallelism=1,ASan=False,windows_backend_sha256=backend['sha256']),
            loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(stage+'-tool-runtime.json',manifest);write(stage+'-command.json',dict(arguments=args))
        stage_args=['-B',str(control/'stage.py'),q['helper_source'],str(out/stage/'owned-process.json'),tool['path'],*args]
        manifest['executable']=q['tools']['python']
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        write(stage+'-runtime.json',manifest);write(stage+'-wrapper-command.json',dict(arguments=stage_args))
        result=execute(manifest,stage_args,base,out/stage,memory_bytes=2*1024**3,maximum_processes=16,
            maximum_wall_seconds=1200,lock_file=base/'locks/contract.lock',monitor=guard)
        write(stage+'-result.json',result)
        assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],stage+'_failed'
        check_source();assert source_closure(source/'Rdk')==before
        if stage=='configure':
            cache=dict(line.split('=',1) for line in (build/'CMakeCache.txt').read_text(encoding='utf-8').splitlines() if '=' in line and not line.startswith('//'))
            flags=cache['CMAKE_CXX_FLAGS:STRING'];assert '/EHsc' in flags.split() and '/GR' in flags.split()
            import re
            compiler_files=list((build/'CMakeFiles').glob('*/CMakeCXXCompiler.cmake'));assert len(compiler_files)==1
            match=re.search(r'set\(CMAKE_CXX_COMPILER \"([^\"]+)\"\)',compiler_files[0].read_text(encoding='utf-8'));assert match
            assert Path(match.group(1)).resolve()==Path(q['tools']['compiler']['path']).resolve()
            write('compiler-profile.json',dict(flags=flags,release=cache['CMAKE_CXX_FLAGS_RELEASE:STRING']))
    interop=json.loads((out/'cross-language.json').read_bytes());assert interop['passed'] and interop['testsRun']==1 and not interop['skipped']
    import xml.etree.ElementTree as ET
    rows=list(ET.parse(out/'ctest.xml').getroot().iter('testcase'))
    assert len(rows)==12 and len({r.attrib['name'] for r in rows})==12
    assert all(r.attrib.get('status')=='run' and not r.findall('failure') and not r.findall('skipped') for r in rows)
    write('binary.json',{n:file_record(build/'Release'/(n+'.exe')) for n in ('recording_contract','recording_model_store','recording_recognition_reader')})
    for record in q['dependencies']:assert file_record(Path(record['path']))==record
    for name,digest in q['controls'].items():assert file_record(control/name)['sha256']==digest
    assert _source_snapshot(Path(q['helper_source']),q['helper_commit'])==helper_before
    accepted=True
except BaseException as error:
    write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()));raise
finally:
    write('terminal.json',dict(execution='completed' if accepted else 'failed',testsRun=12 if accepted else None,
        scope='12 C++ contracts and one native writer/Python proof-source roundtrip; no physical simulation or full SDK',full_R1_R4_acceptance=False,scientific_verdict=None))
